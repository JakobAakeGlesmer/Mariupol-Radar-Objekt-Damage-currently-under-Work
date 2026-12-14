"""One independent LoRA adapter per fold, modality and representation."""
import argparse,json,random,hashlib,time,math
from pathlib import Path
from cohort import split

def inputs(folder,r,mode):
    sensors=['optical','radar'] if mode=='fusion' else [mode]
    info={'charts':{'radar':'VV and VH in dB','optical':'red, NIR reflectance units and NDVI'},
          'chips':{'optical':'RGB on Feb 14 and Mar 13','radar':'VV, VH and VV minus VH in color on Feb 20 and Mar 4'}}
    prompt='Assess the target building on March 14, 2022 from '
    prompt+=' and '.join(info[folder.name][s] for s in sensors)
    prompt+=('. Orange line: February 24. Points are observations.' if folder.name=='charts' else
             '. Each pair is earlier then later. The cyan outline marks the target.')
    prompt+=' Answer 1 for moderate, severe or destroyed, 0 for no visible damage. Return one digit.'
    return [folder/(r['id']+'_'+s+'.png') for s in sensors],prompt

def prepare(rows,fold,validation,balanced):
    train,test=split(rows,fold)
    if validation:
        if validation==fold:raise ValueError('Validation and outer test must differ')
        train,test=split(train,validation)
    counts=[sum(r['label']==k for r in train) for k in [0,1]]
    weights=[len(train)/(2*n) for n in counts] if balanced else [1.,1.]
    return train,test,weights

def main():
    import torch
    from PIL import Image
    from transformers import AutoProcessor,Qwen2_5_VLForConditionalGeneration,set_seed
    from peft import LoraConfig,get_peft_model
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    p.add_argument('mode',choices=['optical','radar','fusion'])
    p.add_argument('fold',type=int,choices=range(1,6))
    p.add_argument('--smoke',action='store_true')
    p.add_argument('--common',action='store_true',help='Intersect chart and chip populations')
    p.add_argument('--output',type=Path,default=Path('runs'))
    p.add_argument('--balanced',action='store_true')
    p.add_argument('--validation',type=int,choices=range(1,6))
    a=p.parse_args()
    if not torch.cuda.is_available():raise RuntimeError('CUDA GPU required by this training script')
    rows=json.loads((a.folder/'manifest.json').read_text())
    if a.common:
        other=json.loads((a.folder.with_name('chips' if a.folder.name=='charts' else 'charts')/'manifest.json').read_text())
        lookup={r['id']:r for r in other}
        rows=[r for r in rows if r['id'] in lookup]
        assert all(r==lookup[r['id']] for r in rows)
    train,test,weights=prepare(rows,a.fold,a.validation,a.balanced)
    print('Training weights',weights,'Evaluation', 'validation' if a.validation else 'test',flush=True)
    if a.validation:a.output=a.output/'validation'/str(a.validation)
    if a.balanced:a.output=a.output/'balanced'
    set_seed(402)
    random.shuffle(train)
    out=a.output/('common' if a.common else 'all')/a.folder.name/a.mode/str(a.fold)
    if a.smoke:train,test,out=train[:4],test[:2],out/'smoke'
    base='Qwen/Qwen2.5-VL-3B-Instruct'
    out.mkdir(parents=True,exist_ok=True)
    identity=[base,a.mode,a.fold,a.folder.name,a.common,a.smoke,train,test]
    if a.validation or a.balanced:identity.extend([a.validation,a.balanced,weights])
    digest=hashlib.sha256(json.dumps(identity,sort_keys=True).encode())
    for row in train+test:
        for path in inputs(a.folder,row,a.mode)[0]:
            digest.update(path.read_bytes())
    key=digest.hexdigest()
    print('Train',len(train),'Test',len(test),'Output',out,flush=True)
    if (out/'complete.json').exists():
        done=json.loads((out/'complete.json').read_text())
        if done['key']!=key:raise ValueError('Different dataset. Choose a new --output directory.')
        validate(json.loads((out/'pred.json').read_text()),test)
        print('Already complete',done)
        return
    processor=AutoProcessor.from_pretrained(base)
    dtype=torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    net=Qwen2_5_VLForConditionalGeneration.from_pretrained(base,dtype=dtype,attn_implementation='sdpa').to('cuda')
    net.config.use_cache=False
    net=get_peft_model(net,LoraConfig(task_type='CAUSAL_LM',r=8,lora_alpha=16,lora_dropout=.05,
                                     target_modules=['q_proj','v_proj']))
    for parameter in net.parameters():
        if parameter.requires_grad: parameter.data=parameter.data.float()
    net.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant':False})
    digits=[processor.tokenizer.encode(x,add_special_tokens=False) for x in ['0','1']]
    assert all(len(d)==1 for d in digits)
    def logits(row):
        paths,prompt=inputs(a.folder,row,a.mode)
        images=[Image.open(path).convert('RGB') for path in paths]
        content=[{'type':'image'} for _ in images]+[{'type':'text','text':prompt}]
        text=processor.apply_chat_template([{'role':'user','content':content}],tokenize=False,add_generation_prompt=True)
        data=processor(text=[text],images=images,return_tensors='pt').to('cuda')
        return net(**data,use_cache=False).logits[:,-1,[d[0] for d in digits]].float()
    opt=torch.optim.AdamW((p for p in net.parameters() if p.requires_grad),lr=5e-5)
    params={k:p for k,p in net.named_parameters() if p.requires_grad}
    ck=out/'resume.pt'
    start=0
    if ck.exists():
        state=torch.load(ck,map_location='cpu',weights_only=True)
        if state['key']!=key or state['params'].keys()!=params.keys():
            raise ValueError('Incompatible checkpoint. Choose another output folder.')
        with torch.no_grad():
            for k,p in params.items():p.copy_(state['params'][k])
        opt.load_state_dict(state['optimizer'])
        torch.set_rng_state(state['cpu'])
        torch.cuda.set_rng_state(state['gpu'])
        start=state['next']
        del state
        print('Restored',start,flush=True)
    net.train()
    since=time.monotonic()
    for j in range(start,len(train)):
        r=train[j]
        loss=torch.nn.functional.cross_entropy(logits(r),torch.tensor([r['label']],device='cuda'))
        loss=loss*weights[r['label']]
        if not torch.isfinite(loss):raise RuntimeError('Nonfinite training loss')
        (loss/min(4,len(train)-4*(j//4))).backward()
        n=j+1
        if n%4==0 or n==len(train):
            torch.nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True)
            opt.step()
            opt.zero_grad()
            if not a.smoke and (n%100==0 or n==len(train)):
                tmp=out/'resume.tmp'
                torch.save(dict(key=key,next=n,params={k:p.detach().cpu() for k,p in params.items()},
                                optimizer=opt.state_dict(),cpu=torch.get_rng_state(),gpu=torch.cuda.get_rng_state()),tmp)
                tmp.replace(ck)
                print('Saved',n,flush=True)
        if n%25==0 or n==len(train) or n==start+4:
            left=(time.monotonic()-since)*(len(train)-n)/(n-start)/60
            print(f'Train {n}/{len(train)} loss {loss.item():.4f} ETA train {left:.1f} min',flush=True)
    net.eval()
    net.save_pretrained(out)
    progress=out/'partial.json'
    pred={}
    if not a.smoke and progress.exists() and start==len(train):
        saved=json.loads(progress.read_text())
        if saved['key']==key:pred=saved['pred']
    with torch.inference_mode():
        for r in test:
            if r['id'] in pred:continue
            score=logits(r).softmax(1)[0,1].item()
            if not math.isfinite(score):raise ValueError('Nonfinite prediction')
            pred[r['id']]=score
            if len(pred)%50==0:
                save_json(progress,dict(key=key,pred=pred))
                print('Test',len(pred),len(test),flush=True)
    validate(pred,test)
    save_json(out/'pred.json',pred)
    if not a.smoke:
        result=dict(key=key,train=len(train),test=len(test),**metrics(pred,test))
        result.update(weights=weights,outer_fold=a.fold,validation_fold=a.validation,
                      evaluation='validation' if a.validation else 'test')
        save_json(out/'complete.json',result)
        print(result,flush=True)
    print(out,len(pred))

def save_json(path,obj):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj,allow_nan=False))
    tmp.replace(path)

def validate(pred,test):
    if set(pred)!={r['id'] for r in test} or not all(0<=v<=1 for v in pred.values()):
        raise ValueError('Missing or invalid test predictions')

def metrics(pred,test):
    from sklearn.metrics import precision_score,recall_score,f1_score,confusion_matrix
    y=[r['label'] for r in test]
    h=[int(pred[r['id']]>=.5) for r in test]
    return dict(precision=float(precision_score(y,h,zero_division=0)),recall=float(recall_score(y,h,zero_division=0)),
                f1=float(f1_score(y,h,zero_division=0)),matrix=confusion_matrix(y,h,labels=[0,1]).tolist())

if __name__=='__main__':main()
