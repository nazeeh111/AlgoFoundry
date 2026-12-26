"""CPU-only, constrained one-token Qwen3 comparison on fixed ASCII prompts.

The only accepted input is the public Qwen3-0.6B GGUF checkpoint
identified below. No download, server, dynamic model code or external
service is involved. NumPy computes full hidden states and the exact
selected rows of the output head after dequantizing the stored weights.
"""
import hashlib
from pathlib import Path
import re
import struct

import numpy as np

SHA256 = "7f4030143c1c477224c5434f8272c662a8b042079a0a584f0a27a1684fe2e1fa"
SIZE = 522640096
N = 28
D = 1024
HEAD = 128
WIDTH = 3072
VOCAB = 151936
EPS = np.float32(1e-6)
SPECIAL = re.compile(r"(<\|im_start\|>|<\|im_end\|>|<think>|</think>)")
PART = re.compile(r"(?i:'s|'t|'re|'ve|'m|'ll|'d)|[^\r\nA-Za-z0-9]?[A-Za-z]+|[0-9]|"
                  r" ?[^\sA-Za-z0-9]+[\r\n]*|\s*[\r\n]+|\s+(?!\S)|\s+")


def require(test, why):
    if not test:
        raise ValueError(why)


class Tokenizer:
    """Qwen2 pre-tokenization restricted to printable ASCII and LF."""
    def __init__(self, metadata):
        self.ids = {s:j for j,s in enumerate(metadata["tokenizer.ggml.tokens"])}
        self.rank = {tuple(s.split(" ")):j for j,s in enumerate(metadata["tokenizer.ggml.merges"])}
        require(self.ids["<|im_start|>"]==151644 and self.ids["<think>"]==151667,
                "unexpected special tokens")
        self.words = {}

    def word(self, part):
        if part not in self.words:
            pieces = list(part.replace(" ",chr(288)).replace("\n",chr(266)))
            while len(pieces)>1:
                pos = min(range(len(pieces)-1),
                          key=lambda i:self.rank.get((pieces[i], pieces[i+1]), VOCAB))
                if (pieces[pos],pieces[pos+1]) not in self.rank:
                    break
                pieces[pos:pos+2] = [pieces[pos]+pieces[pos+1]]
            self.words[part] = tuple(self.ids[z] for z in pieces)
        return self.words[part]

    def __call__(self, text):
        require(all(" "<=x<="~" or x=="\n" for x in text), "prompt outside restricted alphabet")
        tokens = []
        for piece in SPECIAL.split(text):
            if SPECIAL.fullmatch(piece):
                tokens.append(self.ids[piece])
            else:
                for p in PART.findall(piece):
                    tokens.extend(self.word(p))
        return tokens


def header(fp):
    require(fp.read(8)==b"GGUF\x03\x00\x00\x00","GGUF version")
    def one(t):
        return struct.unpack("<"+t, fp.read(struct.calcsize("<"+t)))[0]
    def text():
        return fp.read(one("Q")).decode()
    def get(t):
        if t==8:
            return text()
        if t==9:
            subtype = one("I")
            return [get(subtype) for _ in range(one("Q"))]
        return one("BbHhIif?..Qqd"[t])
    count, fields = one("Q"), one("Q")
    meta = {text():get(one("I")) for _ in range(fields)}
    tensors = {}
    for _ in range(count):
        name = text()
        dims = [one("Q") for _ in range(one("I"))]
        tensors[name] = (tuple(reversed(dims)), one("I"), one("Q"))
    return meta, tensors, (fp.tell()+31)//32*32


def blocks(a, kind):
    """Expand rows of 256-number blocks. See ggml's Q4_K and Q6_K layouts."""
    m = len(a)
    if kind==12:
        d = a[:,:4].view("<f2").astype(np.float32)
        first, second, last = np.split(a[:,4:16],3,axis=1)
        scale = np.concatenate([first&63,(last&15)|((first>>6)<<4)],axis=1)
        bias = np.concatenate([second&63,(last>>4)|((second>>6)<<4)],axis=1)
        nibble = a[:,16:].reshape(m,4,32)
        integers = np.stack([nibble&15,nibble>>4],axis=2).reshape(m,8,32)
        return ((d[:,0:1]*scale)[:,:,None]*integers-(d[:,1:2]*bias)[:,:,None]).reshape(m,256)
    if kind==14:
        d = a[:,208:210].view("<f2").astype(np.float32)
        multiplier = d*a[:,192:208].view("i1")
        low = a[:,:128].reshape(m,2,64)
        bottom = np.stack((low&15,low>>4),axis=2).reshape(m,2,4,32)
        high = a[:,128:192].reshape(m,2,1,32)
        shift = np.array([0,2,4,6],dtype=np.uint8)[None,None,:,None]
        top = ((high>>shift)&3)<<4
        q = (bottom|top).reshape(m,16,16).astype(np.int8)-32
        return (multiplier[:,:,None]*q).reshape(m,256)
    raise ValueError("unexpected quantization")


class File:
    def __init__(self, path):
        path = Path(path)
        require(path.stat().st_size==SIZE,"wrong GGUF size")
        with path.open("rb") as fp:
            require(hashlib.file_digest(fp,"sha256").hexdigest()==SHA256,"wrong GGUF digest")
            fp.seek(0)
            meta,self.tensors,self.start = header(fp)
            self.raw = np.memmap(fp,dtype=np.uint8,mode="r")
        require(meta["general.architecture"]=="qwen3" and meta["qwen3.block_count"]==N
                and meta["qwen3.attention.head_count"]==16
                and meta["qwen3.attention.head_count_kv"]==8
                and meta["qwen3.rope.freq_base"]==1.e6
                and meta["tokenizer.ggml.pre"]=="qwen2", "incompatible model")
        self.tokenize = Tokenizer(meta)

    def read(self,name,rows=None):
        shape,kind,pos = self.tensors[name+".weight"]
        pos += self.start
        if kind in (0,1):
            require(rows is None,"no float row selection")
            return np.ndarray(shape,"<f4" if kind==0 else "<f2",self.raw,offset=pos).astype(np.float32)
        h,w = shape
        require(w%256==0,"unaligned projection")
        stride = {12:144,14:210}[kind]
        r = np.ndarray((h,w//256,stride),np.uint8,self.raw,offset=pos)
        if rows is not None:
            r = r[np.asarray(rows)]
        raw = r.reshape(-1,stride)
        out = np.empty((len(raw),256),dtype=np.float32)
        for i in range(0,len(raw),4096):
            out[i:i+4096] = blocks(raw[i:i+4096],kind)
        return out.reshape(len(r),w)


def norm(x,w):
    return (x/np.sqrt((x*x).mean(axis=-1,keepdims=True)+EPS))*w


def project(x,w):
    return (x.reshape(-1,x.shape[-1])@w.T).reshape(*x.shape[:-1],w.shape[0])


def rope(u,cs,sn):
    a,b = np.split(u,2,axis=-1)
    return np.concatenate((a*cs-b*sn,a*sn+b*cs),axis=-1)


class Model:
    def __init__(self,path):
        self.file = File(path)
        self.tokenize = self.file.tokenize
        self.layers = []
        self.output = self.file.read("output_norm")
        self.digits = self.file.read("output",[self.tokenize.ids[c] for c in "0123456789"])
        for j in range(N):
            def read(name):
                return self.file.read(f"blk.{j}.{name}")
            mats = [np.concatenate([read("attn_"+k) for k in ("q","k","v")]),
                    read("attn_output"),np.concatenate([read("ffn_"+k) for k in ("gate","up")]),
                    read("ffn_down")]
            norms = [read(k+"_norm") for k in ("attn","attn_q","attn_k","ffn")]
            self.layers.append((*mats,*norms))

    def _forward(self,tokens,prefix=None,store=False):
        t = np.asarray(tokens,dtype=np.int32)
        batch,m = t.shape
        start = 0 if prefix is None else prefix[0][0].shape[2]
        require(m>=1 and start+m<=1024 and batch<=32,"invalid context or batch size")
        ids, inverse = np.unique(t.ravel(),return_inverse=True)
        hidden = self.file.read("token_embd",ids)[inverse].reshape(batch,m,D)
        pos = np.arange(start,start+m)
        freq = (1.e6)**(-np.arange(0,HEAD,2)/HEAD)
        angles = (pos[:,None]*freq).astype(np.float32)
        cs,sn = np.cos(angles)[None,None,:,:],np.sin(angles)[None,None,:,:]
        future = np.arange(start+m)[None,:] > pos[:,None]
        history = []
        for j,(wqkv,wo,wgu,wd,na,nq,nk,nf) in enumerate(self.layers):
            qkv = project(norm(hidden,na),wqkv).reshape(batch,m,32,HEAD).transpose(0,2,1,3)
            q = rope(norm(qkv[:,:16],nq),cs,sn)
            k = rope(norm(qkv[:,16:24],nk),cs,sn)
            v = qkv[:,24:]
            if store:
                history.append((k.copy(),v.copy()))
            if prefix is not None:
                def prepend(a,b):
                    return np.concatenate((np.broadcast_to(a,(batch,8,start,HEAD)),b),axis=2)
                k,v = (prepend(a,b) for a,b in zip(prefix[j],(k,v)))
            z = (q.reshape(batch,8,2*m,HEAD)@k.swapaxes(-1,-2)).reshape(batch,16,m,start+m)
            z *= np.float32(HEAD**-.5)
            z[:,:,future] = -np.inf
            z -= z.max(axis=-1,keepdims=True)
            np.exp(z,out=z)
            z /= z.sum(axis=-1,keepdims=True)
            values = (z.reshape(batch,8,2*m,start+m)@v).reshape(batch,16,m,HEAD)
            hidden += project(values.transpose(0,2,1,3).reshape(batch,m,16*HEAD),wo)
            gate,up = np.split(project(norm(hidden,nf),wgu),2,axis=-1)
            act = gate/(1+np.exp(np.clip(-gate,-80.,80.)))
            hidden += project(act*up,wd)
        if store:
            return history
        return norm(hidden,self.output)

    def cache(self, text):
        return self._forward([self.tokenize(text)],store=True)

    def classify(self, texts, cache=None):
        ids = [self.tokenize(line) for line in texts]
        length = max(map(len,ids))
        padded = [z+[0]*(length-len(z)) for z in ids]
        h = self._forward(padded,cache)
        logits = h[np.arange(len(ids)),np.array(list(map(len,ids)))-1]@self.digits.T
        require(np.isfinite(logits).all(), "nonfinite digit scores")
        return logits
