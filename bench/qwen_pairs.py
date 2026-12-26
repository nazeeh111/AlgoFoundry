"""The early eight-format numeric-pair probe, separate from any scored case."""
from argparse import ArgumentParser
from pathlib import Path
import numpy as np
from bench.frozen_qwen import Model
from algofoundry.scan_search import save
from time import process_time as clock
p=ArgumentParser(description=__doc__)
p.add_argument("--model",type=Path,required=True)
p.add_argument("--out",type=Path,required=True)
args=p.parse_args()
m=Model(args.model)
pairs=[(1,7),(4,9),(10,17),(25,72),(65,90),(30,31),(37,50),(94,97),(39,90),(19,98),(9,59),(0,1)]
demos='Cost 0 = 75, cost 1 = 82, best option: 0\nCost 0 = 61, cost 1 = 39, best option: 1\nCost 0 = 27, cost 1 = 55, best option: 0\nCost 0 = 93, cost 1 = 23, best option: 1\n'
tests=[
 ('minimal','<|im_start|>user\nChoose the lower price. Reply only with the cheaper option number 0 or 1.\n','Option 0 costs {}. Option 1 costs {}.<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n'),
 ('explain','<|im_start|>user\nSelect the cheaper option. Respond with just its index.\n','Option 0 cost: {}\nOption 1 cost: {}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\nThe cheaper option is '),
 ('short','Choose the lower cost.\n'+demos,'Cost 0 = {}, cost 1 = {}, best option: '),
 ('math','Output 0 if the left number is smaller. Otherwise output 1.\n(57, 38) = 1\n(32, 45) = 0\n(21, 57) = 0\n(94, 65) = 1\n', '({}, {}) = '),
 ('comparison','<|im_start|>user\nWe are comparing costs. I want to know which price is smaller. ','Is {} less than {}? Respond 1 if true or 0 if false.<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n'),
 ('instruct','<|im_start|>user\nPick the less expensive option. Reply only 0 or 1.\n'+demos,'Cost 0 = {}, cost 1 = {}, best option:<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n'),
 ('best','<|im_start|>user\nChoose the row with the minimum loss. Which row has the smaller number?\n','Row 0: {}\nRow 1: {}\nAnswer only with the row number.<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n'),
 ('estimate','Compare the costs and choose the lower one.\n','Option 0 costs {} and option 1 costs {}. The cheaper option is option ')]
out={}
for tag,com,f in tests:
 full=[f.format(a,b) for a,b in pairs]+[f.format(b,a) for a,b in pairs]
 prefix=com.rstrip(' ')
 full=[com[len(prefix):]+z for z in full]
 assert all(m.tokenize(prefix)+m.tokenize(s)==m.tokenize(prefix+s) for s in full)
 mem=m.cache(prefix)
 r=m.classify(full,mem)
 first=(r[:,0]-r[:,1])*(-1 if tag=='comparison' else 1)
 d=first[:len(pairs)]-first[len(pairs):]
 n=int((first[:len(pairs)]>0).sum()+(first[len(pairs):]<0).sum())
 print(tag,int((d>0).sum()),n,np.round(d,2).tolist(),round(clock(),3),flush=True)
 out[tag]=dict(prefix=prefix,suffix=full,score=r.tolist())
save(args.out,out)
