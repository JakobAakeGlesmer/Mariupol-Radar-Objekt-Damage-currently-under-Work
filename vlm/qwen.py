"""One independent LoRA adapter per fold, modality and representation."""
import argparse,json,random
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
    a=p.parse_args()
    if not torch.cuda.is_available():raise RuntimeError('CUDA GPU required by this training script')
    rows=json.loads((a.folder/'manifest.json').read_text())
    if a.common:
        other=json.loads((a.folder.with_name('chips' if a.folder.name=='charts' else 'charts')/'manifest.json').read_text())
        lookup={r['id']:r for r in other}
        rows=[r for r in rows if r['id'] in lookup]
        assert all(r==lookup[r['id']] for r in rows)
    train,test=split(rows,a.fold)
    set_seed(402)
    random.shuffle(train)
    out=Path('runs')/('common' if a.common else 'all')/a.folder.name/a.mode/str(a.fold)
    if a.smoke:train,test,out=train[:4],test[:2],out/'smoke'
    base='Qwen/Qwen2.5-VL-3B-Instruct'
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
    net.train()
    for j,r in enumerate(train):
        loss=torch.nn.functional.cross_entropy(logits(r),torch.tensor([r['label']],device='cuda'))
        if not torch.isfinite(loss):raise RuntimeError('Nonfinite training loss')
        (loss/min(4,len(train)-4*(j//4))).backward()
        if (j+1)%4==0 or j+1==len(train):
            torch.nn.utils.clip_grad_norm_(net.parameters(),1.)
            opt.step();opt.zero_grad()
        if j%100==0:print(j,len(train),float(loss.detach()),flush=True)
    net.eval()
    with torch.inference_mode():
        pred={r['id']:logits(r).softmax(1)[0,1].item() for r in test}
    out.mkdir(exist_ok=True,parents=True)
    net.save_pretrained(out)
    (out/'pred.json').write_text(json.dumps(pred))
    print(out,len(pred))
if __name__=='__main__':main()
