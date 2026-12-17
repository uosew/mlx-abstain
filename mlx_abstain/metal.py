"""Specialized, opt-in Metal path for the 8-cycle RC demo."""

import mlx.core as mx
from .models import Harmonic

_SOURCE = r"""
uint i = thread_position_in_grid.x;
uint off = i*256;
float2 blocks[8];
float2 coeff = float2(0);
float mean = 0;
bool valid = true;
for(int j=0;j<8;j++){
    float2 b = float2(0);
    for(int t=0;t<32;t++){
        float y = x[off+32*j+t];
        valid = valid && ((as_type<uint>(y) & 0x7f800000u) != 0x7f800000u);
        mean += y;
        b += y*float2(design[2*t],design[2*t+1]);
    }
    blocks[j] = b;
    coeff += b;
}
coeff *= .125f;
mean /= 256.f;
float4 centers=0.f, moments=0.f; float peak=0;
float4 increments=0.f; float residualMean=0;
float ss=0, lag=0, last=0, tail=0, sig2=0, res2=0;
for(int t=0;t<256;t++){
    int q = (t%32)*2;
    float fit=16.f*dot(coeff,float2(design[q],design[q+1]));
    float r=x[off+t]-fit;
    residualMean+=r/256.f;
    float z=r-mean;
    peak=max(peak,abs(z));
    int group=t/64; if(t%64)increments[group]+=(z-last)*(z-last);
    float diff=r-centers[group];
    centers[group]+=diff/float(1+t%64);
    moments[group]+=diff*(r-centers[group]);
    lag+=z*last;
    last=z;
    ss+=z*z;
    res2+=r*r;
    sig2+=fit*fit;
    if(t>=192) tail+=r;
}
float signal=sqrt(sig2/256.f);
float denom=max(1e-10f,signal);
float sigma=max(1e-10f,sqrt(res2/256.f));
float rho=lag/max(ss,1e-20f);
float factor=max(1.f,(1.f+rho)/max(.01f,1.f-rho));
float ess=ss>0 ? 256.f/factor : 0;
float local=sigma*sqrt(factor/128.f);
float varsum=0, delta=0, widest=0;
for(int h=0;h<8;h++){
    float2 u=float2(future[h],future[8+h]);
    float p=dot(coeff,u);
    float v=0;
    for(int j=0;j<8;j++){
        float d=dot(blocks[j],u)-p;
        v+=d*d;
    }
    float diff=(dot(blocks[7],u)-p)*(8.f/7.f);
    delta+=diff*diff;
    varsum+=v;
    float se=max(1e-10f,max(local,sqrt(v/56.f)));
    pred[8*i+h]=p;
    width[8*i+h]=se*quant[h];
    joint[8*i+h]=se*sim;
    widest=max(widest,se*quant[h]);
}
float energy=(signal/sigma)*(signal/sigma);
float stability=sqrt(varsum/64.f)/denom;
float change=max(sqrt(delta/8.f),abs(tail/64.f))/denom;
float rel=widest/denom;
float floorV=max(1e-20f,ss/256.f*1e-6f);
float ratio=(max(max(moments.x,moments.y),max(moments.z,moments.w))/64.f+floorV)/
    (min(min(moments.x,moments.y),min(moments.z,moments.w))/64.f+floorV);
bool hetero=ratio>limits[7]*(1.f+4.f*max(abs(rho)-.5f,0.f));
bool impulse=false;
// Exact median and MAD are needed only after the necessary peak test.
bool step=false;
if(limits[8]>0){
    float jump=(increments.w/63.f+floorV)/((increments.x+increments.y+increments.z)/189.f+floorV);
    hetero=max(ratio/(1.f+4.f*max(abs(rho)-.35f,0.f)),jump*1.25f)>limits[7];
    float normalized=peak/sqrt(max(ss/256.f,1e-20f));
    impulse=normalized>limits[6] && (!hetero || normalized>8.f);
    float within=max((moments.x+moments.y+moments.z+moments.w)/256.f,1e-20f);
    float localR=clamp(1.f-(1.f-rho)*max(ss/256.f,1e-20f)/within,-.99f,.99f);
    float inflate=max(1.f,(1.f+localR)/(1.f-localR));
    step=abs(tail/64.f-residualMean)*sqrt(256.f/(3.f*within*inflate))>(limits[9]>0 ? 3.27f : 3.75f);
    if(limits[9]>0 && !hetero){
        float a=clamp(localR,-.95f,.95f);
        float weight=a/(1.f+a*a), left=0, mid=0, top=0, sumsq=0, edge=0;
        for(int t=0;t<256;t++){
            int q=(t%32)*2;
            float right=x[off+t]-16.f*dot(coeff,float2(design[q],design[q+1]))-mean;
            if(t==1)edge=abs(mid-a*right);
            if(t>=2){
                float e=mid-weight*(left+right);
                top=max(top,abs(e)); sumsq+=e*e;
            }
            left=mid; mid=right;
        }
        edge=max(edge,abs(mid-a*left));
        impulse=normalized>8.f || max(top,edge/sqrt(1.f+a*a))>4.10f*sqrt(max(sumsq/254.f,1e-20f));
    }
}
else if(valid && peak>8.0f*sqrt(max(ss/256.f,1e-20f))){
    // If a strict majority lies within R of the center, the median
    // lies there too, so MAD <= 2R and the largest deviation >= peak-R.
    // Prove the same predicate cheaply before falling back to exact ranks.
    float radius=peak/(2.f+2.f*1.4826f*limits[6]);
    int inside=0;
    for(int t=0;t<256;t++){
        int q=(t%32)*2;
        float z=x[off+t]-16.f*dot(coeff,float2(design[q],design[q+1]))-mean;
        inside+=abs(z)<=radius;
    }
    if(inside>128 && peak-radius>limits[6]*1e-10f){
        impulse=true;
    }else{
    float v[256];
    for(int t=0;t<256;t++){
        int q=(t%32)*2;
        v[t]=x[off+t]-16.f*dot(coeff,float2(design[q],design[q+1]));
    }
    float maxdev=0;
    for(int pass=0;pass<2;pass++){
        for(int a=1;a<256;a++){
            float item=v[a];
            int b=a;
            while(b>0 && v[b-1]>item){v[b]=v[b-1];--b;}
            v[b]=item;
        }
        float median=.5f*(v[127]+v[128]);
        if(pass==0){
            for(int t=0;t<256;t++){ v[t]=abs(v[t]-median); maxdev=max(maxdev,v[t]); }
        } else impulse=maxdev>limits[6]*max(1.4826f*median,1e-10f);
    }
}
}
uint bits=as_type<uint>(energy+rho+ess+change+rel+stability+res2+sig2);
code[i]=!valid ? 1 : (bits & 0x7f800000u)==0x7f800000u ? 12 :
    (energy<limits[0] || signal<1e-8f) ? 2 :
    impulse ? 10 : ((step || change>limits[1]) && abs(rho)>.65f) ? 3 : hetero ? 11 :
    ((step || change>limits[1]) && change<=1.5f) ? 3 :
    stability>limits[2] ? 4 :
    (ess<limits[3] && abs(rho)<=.7f) ? 6 :
    rel>limits[4] ? 7 :
    change>1.5f ? 8 :
    (ess<limits[3] && abs(rho)>.7f) ? 9 : 0;
"""


def fused_harmonic(model, gate):
    """Build after calibration. Returns prediction, two half-widths and decision code."""
    if (
        type(model) is not Harmonic
        or model.period != 32
        or model.future.shape != (2, 8)
    ):
        raise ValueError("requires Harmonic(32,8)")
    if (
        gate.mode != "fast"
        or gate.method is not None
        or gate.factors is None
        or gate.period != 32
        or gate.length != 256
        or gate.factors[0].shape != (8,)
    ):
        raise ValueError("requires matching calibrated fast gate")
    config = dict(
        energy=1.0,
        change=0.25,
        stability=0.22,
        ess=8.0,
        uncertainty=0.15,
        support=0.75,
        impulse=8.0,
        variance=12.0,
        sensitive=False,
        innovations=False,
    )
    if set(gate.thresholds) - set(config):
        raise ValueError("unsupported thresholds")
    config.update(gate.thresholds)
    if config["support"] > 1:
        raise ValueError("invalid support")
    limits = mx.array(list(config.values()), dtype=mx.float32)
    args = [model.project, model.future, *gate.factors, limits]
    mx.eval(*args)
    kernel = mx.fast.metal_kernel(
        name="abstain_harmonic",
        input_names=["x", "design", "future", "quant", "sim", "limits"],
        output_names=["pred", "width", "joint", "code"],
        source=_SOURCE,
    )

    def forward(x):
        if x.ndim != 2 or x.shape[1] != 256 or not x.size or x.dtype != mx.float32:
            raise ValueError("expected float32 [batch,256]")
        n = x.shape[0]
        return kernel(
            inputs=[x, *args],
            grid=(n, 1, 1),
            threadgroup=(min(32, n), 1, 1),
            output_shapes=[(n, 8)] * 3 + [(n,)],
            output_dtypes=[mx.float32] * 3 + [mx.int32],
        )

    return forward
