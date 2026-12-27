#include "reader.h"
#include <math.h>
#include <stdlib.h>
#include <string.h>
#define NF r->nf
#define IDX(w,l) ((size_t)((w)*RD_LAGS+(l))*NF)
static double *dz(size_t n){ double *p=calloc(n?n:1,sizeof(double)); return p; }
static void grow(Reader *r,int extra){
    int o=r->max_words,n=o+extra; size_t a=(size_t)o*RD_LAGS*NF,b=(size_t)n*RD_LAGS*NF; double **P[]={&r->cnt,&r->mean,&r->m2,&r->dn,&r->dmean,&r->dvar};
    for(int i=0;i<6;i++){ *P[i]=realloc(*P[i],b*sizeof(double)); memset(*P[i]+a,0,(b-a)*sizeof(double)); }
    int cd=RD_WIN*r->ns; r->cent=realloc(r->cent,(size_t)n*cd*sizeof(double)); memset(r->cent+(size_t)o*cd,0,(size_t)extra*cd*sizeof(double));
    r->occ=realloc(r->occ,(size_t)n*RD_LAGS*sizeof(int)); r->occ_last=realloc(r->occ_last,(size_t)n*RD_LAGS*sizeof(int));
    for(size_t i=(size_t)o*RD_LAGS;i<(size_t)n*RD_LAGS;i++){ r->occ[i]=0; r->occ_last[i]=-1; }
    r->alive=realloc(r->alive,n*sizeof(int)); r->uses=realloc(r->uses,n*sizeof(int)); r->episodes=realloc(r->episodes,n*sizeof(int)); r->last_seen=realloc(r->last_seen,n*sizeof(long));
    for(int i=o;i<n;i++){ r->alive[i]=0; r->uses[i]=0; r->episodes[i]=0; r->last_seen[i]=-1000000000L; }
    r->max_words=n;
}
Reader *rd_new(int ns,int nf,int words,double radius){
    Reader *r=calloc(1,sizeof(Reader)); r->ns=ns; r->nf_in=nf; r->nf=2*nf; r->max_words=0; r->radius=radius;
    r->consistency=.35; r->fit=.35; r->doubt_limit=.1; r->doubt_memory=3000; r->memory=300; r->adapt=300; r->salience=1; r->room=.1;
    r->min_count=8; r->min_episodes=4; r->episode_gap=200; r->doubt_min=30; r->min_occasions=5; r->recur=3; r->grow_to=16*words;
    r->smean=dz(ns); r->sm2=dz(ns); r->fmean=dz(nf); r->fm2=dz(nf); r->amean=dz(nf); r->am2=dz(nf); r->base=dz(nf); r->sbuf=dz(RD_WIN*ns);
    r->fz=dz(2*nf); r->err=dz(2*nf); r->read=calloc(2*nf,sizeof(int)); r->best_lag=calloc(2*nf,sizeof(int)); r->cand_c=dz((size_t)RD_CAND*RD_WIN*ns);
    for(int i=0;i<RD_CAND;i++) r->cand_last[i]=-1000000000L;
    r->ask=-1; grow(r,words); return r;
}
void rd_free(Reader *r){ void *P[]={r->smean,r->sm2,r->fmean,r->fm2,r->amean,r->am2,r->base,r->sbuf,r->cent,r->cnt,r->mean,r->m2,r->dn,r->dmean,r->dvar,r->occ,r->occ_last,r->alive,r->uses,r->episodes,r->last_seen,r->cand_c,r->fz,r->err,r->read,r->best_lag,r};
    for(size_t i=0;i<sizeof P/sizeof*P;i++) free(P[i]); }
static void clear_word(Reader *r,int w){
    double *P[]={r->cnt,r->mean,r->m2,r->dn,r->dmean,r->dvar}; for(int i=0;i<6;i++) memset(P[i]+IDX(w,0),0,(size_t)RD_LAGS*NF*sizeof(double));
    for(int l=0;l<RD_LAGS;l++){ r->occ[w*RD_LAGS+l]=0; r->occ_last[w*RD_LAGS+l]=-1; }
    r->episodes[w]=0; r->last_seen[w]=-1000000000L; r->uses[w]=0; r->alive[w]=0;
}
static int all_alive(Reader *r){ for(int i=0;i<r->max_words;i++) if(!r->alive[i]) return 0; return 1; }
static int new_word(Reader *r,const double *v){
    int w,cd=RD_WIN*r->ns; if(r->n_words<r->max_words) w=r->n_words++; else { w=0; for(int i=0;i<r->max_words;i++) if(!r->alive[i]){ w=i; break; } clear_word(r,w); }
    memcpy(r->cent+(size_t)w*cd,v,cd*sizeof(double)); r->alive[w]=1; r->uses[w]=1; return w;
}
static void candidate(Reader *r,const double *v){
    int cd=RD_WIN*r->ns,k=0; double best=INFINITY; r->has_cand=1;
    for(int i=0;i<RD_CAND;i++){ double d=INFINITY; if(r->cand_used[i]){ d=0; for(int j=0;j<cd;j++){ double e=r->cand_c[i*cd+j]-v[j]; d+=e*e; } d=sqrt(d);} if(d<best){ best=d; k=i; } }
    if(best<=r->radius){ for(int j=0;j<cd;j++) r->cand_c[k*cd+j]+=.05*(v[j]-r->cand_c[k*cd+j]);
        if(r->t-r->cand_last[k]>r->episode_gap) r->cand_occ[k]++; r->cand_last[k]=r->t; return; }
    double lo=INFINITY; k=0; for(int i=0;i<RD_CAND;i++){ double s=r->cand_used[i]?(double)r->cand_occ[i]*1e10+(double)r->cand_last[i]:-1; if(s<lo){ lo=s; k=i; } }
    memcpy(r->cand_c+k*cd,v,cd*sizeof(double)); r->cand_occ[k]=1; r->cand_last[k]=r->t; r->cand_used[k]=1;
}
static int word(Reader *r,const double *sz){                       /* -1: none */
    int ns=r->ns,cd=RD_WIN*ns; if(r->nbuf==RD_WIN){ memmove(r->sbuf,r->sbuf+ns,(cd-ns)*sizeof(double)); memcpy(r->sbuf+cd-ns,sz,ns*sizeof(double)); }
    else { memcpy(r->sbuf+r->nbuf*ns,sz,ns*sizeof(double)); r->nbuf++; }
    if(r->nbuf<RD_WIN) return -1;
    const double *v=r->sbuf; if(r->n_words==0) return new_word(r,v);
    double best=INFINITY; int w=0;
    for(int i=0;i<r->n_words;i++){ if(!r->alive[i]) continue; const double *c=r->cent+(size_t)i*cd; double d=0; for(int j=0;j<cd;j++){ double e=c[j]-v[j]; d+=e*e; } if(d<best){ best=d; w=i; } }
    best=sqrt(best);
    if(best>r->radius&&(r->n_words<r->max_words||!all_alive(r))) return new_word(r,v);
    if(best>r->radius){ r->crowded++; r->unplaced=1; candidate(r,v); return -1; }
    double *c=r->cent+(size_t)w*cd; for(int j=0;j<cd;j++) c[j]+=.02*(v[j]-c[j]); r->uses[w]++; return w;
}
static void hear(Reader *r,int w){ int n=r->nhist<RD_LAGS?r->nhist:RD_LAGS-1; memmove(r->hist+1,r->hist,n*sizeof(int)); r->hist[0]=w; if(r->nhist<RD_LAGS) r->nhist++; }
static double soften(double z){ double a=fabs(z); return a<=1?z:(z>0?1:-1)*(1+log(a)); }
static void feel(Reader *r,const double *felt,int learn){
    int n=r->nf_in; double dev;
    for(int k=0;k<n;k++){ double sd=sqrt(r->fm2[k]/(r->fn-1))+1e-9; r->fz[k]=r->fn<2?0:(felt[k]-r->fmean[k])/sd; r->fz[k]=soften(r->fz[k]); }
    if(!r->has_base){ memcpy(r->base,r->fz,n*sizeof(double)); r->has_base=1; }
    double tmp[64]; for(int k=0;k<n;k++){ dev=r->fz[k]-r->base[k]; tmp[k]=dev; r->base[k]+=dev/r->adapt; }
    if(learn){ r->n_seen++; if(r->n_seen>2*(long)r->adapt){ r->an++; for(int k=0;k<n;k++){ double d=tmp[k]-r->amean[k]; r->amean[k]+=d/r->an; r->am2[k]+=d*(tmp[k]-r->amean[k]); } } }
    for(int k=0;k<n;k++) r->fz[n+k]=r->an>1?(tmp[k]-r->amean[k])/(sqrt(r->am2[k]/(r->an-1))+1e-9):0;
}
static void do_read(Reader *r){
    int n=NF; for(int k=0;k<n;k++){ r->read[k]=-1; r->err[k]=INFINITY; r->best_lag[k]=-1; }
    int any=0; for(int l=0;l<r->nhist;l++) if(r->hist[l]>=0){ any=1; break; }
    r->why=1; if(!any||r->fn<200) return;
    const double c0=r->consistency,fit=r->fit;
    for(int l=0;l<r->nhist;l++){ int w=r->hist[l]; if(w<0||r->episodes[w]<r->min_episodes||r->occ[w*RD_LAGS+l]<r->min_occasions) continue; size_t i=IDX(w,l);
        const double *cn=r->cnt+i,*mu=r->mean+i,*m2=r->m2+i,*dn=r->dn+i,*dm=r->dmean+i,*dv=r->dvar+i;
        for(int k=0;k<n;k++){ if(cn[k]<r->min_count||dn[k]<r->doubt_min||dv[k]>=r->doubt_limit) continue; double v=m2[k]/(cn[k]-1>1?cn[k]-1:1); if(v>=c0) continue;
            double e=mu[k]-r->fz[k],s=dm[k]-r->fz[k]; e*=e; if(s*s>=fit) continue; if(e<r->err[k]){ r->err[k]=e; r->best_lag[k]=l; } } }
    for(int k=0;k<n;k++) if(r->err[k]<fit) r->read[k]=r->hist[r->best_lag[k]];
    for(int k=r->nf_in;k<n;k++) if(fabs(r->fz[k])<r->salience) r->read[k]=-2;
    if(r->ask>=0){ int near=0,steady=0,settled=0,yes=0; for(int c=0;c<2;c++){ int k=r->ask+c*r->nf_in; if(r->read[k]>=0) yes=1; if(c&&fabs(r->fz[k])<r->salience) continue;
        for(int l=0;l<r->nhist;l++){ int w=r->hist[l]; if(w<0) continue; size_t i=IDX(w,l)+k; double cn=r->cnt[i]; if(cn<r->min_count) continue; double e=r->mean[i]-r->fz[k]; if(e*e>=fit) continue; near=1;
            if(r->m2[i]/(cn-1>1?cn-1:1)>=c0) continue; steady=1; if(r->dn[i]<r->doubt_min||r->dvar[i]>=r->doubt_limit||r->episodes[w]<r->min_episodes||r->occ[w*RD_LAGS+l]<r->min_occasions) continue; settled=1; } }
        r->why=yes?0:settled?4:steady?3:near?2:1; }
}
static void learn(Reader *r){
    int n=NF; const double M=r->memory,A=1/r->doubt_memory;
    for(int l=0;l<r->nhist;l++){ int w=r->hist[l]; if(w<0) continue; int q=w*RD_LAGS+l; if(r->occ_last[q]!=r->episodes[w]) r->occ[q]++; r->occ_last[q]=r->episodes[w]; size_t i=IDX(w,l);
        double *restrict cn=r->cnt+i,*restrict mu=r->mean+i,*restrict m2=r->m2+i,*restrict dn=r->dn+i,*restrict dm=r->dmean+i,*restrict dv=r->dvar+i; const double *restrict f=r->fz;
        for(int k=0;k<n;k++){ if(cn[k]>=M){ m2[k]*=(M-2)/(cn[k]-1>1?cn[k]-1:1); cn[k]=M-1; }
            cn[k]+=1; double d=f[k]-mu[k]; mu[k]+=d/cn[k]; m2[k]+=d*(f[k]-mu[k]); dn[k]+=1; double a=A>1/dn[k]?A:1/dn[k],dd=mu[k]-dm[k]; dm[k]+=a*dd; dv[k]=(1-a)*(dv[k]+a*dd*dd); } }
}
void rd_live(Reader *r,const double *sensed,const double *felt){
    int ns=r->ns; double sz[256]; r->sn++; for(int j=0;j<ns;j++){ double d=sensed[j]-r->smean[j]; r->smean[j]+=d/r->sn; r->sm2[j]+=d*(sensed[j]-r->smean[j]); }
    r->fn++; for(int k=0;k<r->nf_in;k++){ double d=felt[k]-r->fmean[k]; r->fmean[k]+=d/r->fn; r->fm2[k]+=d*(felt[k]-r->fmean[k]); }
    for(int j=0;j<ns;j++) sz[j]=r->sn<2?0:(sensed[j]-r->smean[j])/(sqrt(r->sm2[j]/(r->sn-1))+1e-9);
    feel(r,felt,1); r->unplaced=0; int w=word(r,sz); r->sensed_word=w;
    if(w<0&&r->unplaced) hear(r,-1);
    if(w>=0){ if(r->t-r->last_seen[w]>r->episode_gap) r->episodes[w]++; r->last_seen[w]=r->t; hear(r,w); }
    do_read(r); learn(r); r->t++;
}
static double unsoften(double z){ double a=fabs(z); return a<=1?z:(z>0?1:-1)*exp(a-1); }
static int nearest(Reader *r,const double *sz){                    /* as word(), but nothing moves and nothing is born */
    int ns=r->ns,cd=RD_WIN*ns; if(r->nbuf==RD_WIN){ memmove(r->sbuf,r->sbuf+ns,(cd-ns)*sizeof(double)); memcpy(r->sbuf+cd-ns,sz,ns*sizeof(double)); }
    else { memcpy(r->sbuf+r->nbuf*ns,sz,ns*sizeof(double)); r->nbuf++; }
    if(r->nbuf<RD_WIN) return -1;
    double best=INFINITY; int w=-1;
    for(int i=0;i<r->n_words;i++){ if(!r->alive[i]) continue; const double *c=r->cent+(size_t)i*cd; double d=0; for(int j=0;j<cd;j++){ double e=c[j]-r->sbuf[j]; d+=e*e; } if(d<best){ best=d; w=i; } }
    return w>=0&&sqrt(best)<=r->radius?w:-1;
}
void rd_listen(Reader *r,const double *sensed,const double *felt){
    int ns=r->ns; double sz[256]; for(int j=0;j<ns;j++) sz[j]=r->sn<2?0:(sensed[j]-r->smean[j])/(sqrt(r->sm2[j]/(r->sn-1))+1e-9);
    feel(r,felt,0); int w=nearest(r,sz); r->sensed_word=w; hear(r,w); do_read(r); r->t++;
}
int rd_called(const Reader *r,int k,double *raw){
    double lo=INFINITY,mu=0; if(r->fn<200) return 0;
    for(int l=0;l<r->nhist;l++){ int w=r->hist[l]; if(w<0||!r->alive[w]||r->episodes[w]<r->min_episodes||r->occ[w*RD_LAGS+l]<r->min_occasions) continue; size_t i=IDX(w,l)+k;
        double cn=r->cnt[i]; if(cn<r->min_count||r->dn[i]<r->doubt_min||r->dvar[i]>=r->doubt_limit) continue; double v=r->m2[i]/(cn-1>1?cn-1:1); if(v>=r->consistency) continue; if(v<lo){ lo=v; mu=r->mean[i]; } }
    if(lo==INFINITY) return 0; *raw=r->fmean[k]+unsoften(mu)*sqrt(r->fm2[k]/(r->fn-1)); return 1;
}
void rd_sleep(Reader *r,const double *felt){ feel(r,felt,0); hear(r,-1); do_read(r); r->t++; }
static int meaningful(Reader *r,int w){
    for(int l=0;l<RD_LAGS;l++){ if(r->occ[w*RD_LAGS+l]<r->min_occasions) continue; size_t i=IDX(w,l);
        for(int k=0;k<NF;k++){ double c=r->cnt[i+k],v=r->m2[i+k]/(c-1>1?c-1:1); if(c>=r->min_count&&v<r->consistency&&fabs(r->mean[i+k])>1) return 1; } }
    return 0;
}
void rd_wake(Reader *r){
    int n=r->n_words,cd=RD_WIN*r->ns; r->retired=0; r->last_born=0; int gone[4096]={0};
    for(int w=0;w<n;w++) if(r->alive[w]&&r->t-r->last_seen[w]>5000&&r->uses[w]<200){ clear_word(r,w); r->retired++; gone[w]=1; }
    if(r->has_cand){
        int ripe[RD_CAND],nr=0; for(int i=0;i<RD_CAND;i++) if(r->cand_used[i]&&r->cand_occ[i]>=r->recur) ripe[nr++]=i;
        for(int i=1;i<nr;i++){ int x=ripe[i],j=i; while(j>0&&r->cand_occ[ripe[j-1]]<r->cand_occ[x]){ ripe[j]=ripe[j-1]; j--; } ripe[j]=x; }   /* most met first */
        int lim=(int)ceil(r->room*r->max_words); if(nr>lim) nr=lim;
        int freep=r->max_words-n; for(int w=0;w<n;w++) freep+=!r->alive[w];
        int k=nr-freep;
        if(k>0){ int let=0; while(let<k){ int b=-1; for(int w=0;w<n;w++) if(r->alive[w]&&!gone[w]&&r->t-r->last_seen[w]>5000&&(b<0||r->last_seen[w]<r->last_seen[b])&&!meaningful(r,w)) b=w; if(b<0) break; clear_word(r,b); gone[b]=1; r->retired++; let++; }
            int missing=k-let; if(missing>0&&r->grow_to>r->max_words){ int e=missing<r->grow_to-r->max_words?missing:r->grow_to-r->max_words; grow(r,e); } }
        for(int i=0;i<nr;i++){ if(r->n_words>=r->max_words&&all_alive(r)) break; int w=new_word(r,r->cand_c+ripe[i]*cd); r->last_seen[w]=r->t; r->cand_used[ripe[i]]=0; r->cand_occ[ripe[i]]=0; r->last_born++; }
    }
    r->crowded=0; for(int l=0;l<r->nhist;l++){ int h=r->hist[l]; if(h>=0&&(gone[h]||!r->alive[h])) r->hist[l]=-1; }
}
void rd_life(Reader *r,long n,const double *X,const double *F,const unsigned char *awake,unsigned char *out){
    int was=1; for(long t=0;t<n;t++){ if(awake[t]){ if(!was) rd_wake(r); rd_live(r,X+t*r->ns,F+t*r->nf_in); for(int k=0;k<r->nf_in;k++) out[t*r->nf_in+k]=r->read[k]>=0||r->read[r->nf_in+k]>=0; }
        else { rd_sleep(r,F+t*r->nf_in); for(int k=0;k<r->nf_in;k++) out[t*r->nf_in+k]=0; } was=awake[t]; }
}
void rd_set(Reader *r,double consistency,double fit,double memory,double doubt_memory,double doubt_limit,int min_occasions){ r->consistency=consistency; r->fit=fit; r->memory=memory; r->doubt_memory=doubt_memory; r->doubt_limit=doubt_limit; r->min_occasions=min_occasions; }
int rd_words(Reader *r){ int n=0; for(int i=0;i<r->n_words;i++) n+=r->alive[i]; return n; }
void rd_life_why(Reader *r,long n,const double *X,const double *F,const unsigned char *awake,int k,unsigned char *why,float *z){
    int was=1; r->ask=k; for(long t=0;t<n;t++){ if(awake[t]){ if(!was) rd_wake(r); rd_live(r,X+t*r->ns,F+t*r->nf_in); why[t]=(unsigned char)r->why; } else { rd_sleep(r,F+t*r->nf_in); why[t]=9; } z[t]=(float)r->fz[k]; was=awake[t]; }
    r->ask=-1;
}
