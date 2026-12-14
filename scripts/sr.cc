// Copyright (C) 2026 bryant24hao and contributors
// SPDX-License-Identifier: AGPL-3.0-only
#define ACCELERATE_NEW_LAPACK
#include <Accelerate/Accelerate.h>
#include <vector>
#include <string>
#include <cmath>
#include <cstdio>
#include <cassert>
#include <algorithm>
#include <chrono>
#include <cstring>
using namespace std;
struct SR{
 struct Conv{int C,K;vector<float> w,b,a;};
 Conv layers[34];
 SR(){auto f=fopen("weights.bin","rb");if(!f){perror("weights.bin");exit(1);}for(int i=0;i<34;i++){
 auto& l=layers[i];l.C=i?64:3;l.K=i==33?48:64;
 auto read=[&](int n,vector<float>&a){a.resize(n);int cnt=fread(a.data(),sizeof(float),n,f);if(cnt!=n)abort();};
 read(l.C*l.K*9,l.w);read(l.K,l.b);if(i<33)read(l.K,l.a);
 }if(fgetc(f)!=EOF)abort();fclose(f);}
 vector<float> buf1,buf2,col;
 void pass(const vector<unsigned char>&img,int w,int h,vector<unsigned char>&out){
 const int H=h+24,W=w+24;buf1.resize(W*H*64);buf2.resize(W*H*64);
 // Symmetric context for the conv filters. Input is one RGB key plate.
 for(int y=0;y<H;y++)for(int x=0;x<W;x++)for(int c=0;c<3;c++){
 int ix=w-1-abs(w-1-abs(x-12)),iy=h-1-abs(h-1-abs(y-12));
 buf1[(y*W+x)*3+c]=img[(iy*w+ix)*3+c]/255.f;
 }
 int maxrows=8;col.resize(maxrows*W*576);
 for(int i=0;i<34;i++){auto &l=layers[i]; int C=l.C,K=l.K;auto A=buf1.data(),B=buf2.data();
 for(int start=0;start<H;start+=maxrows){int end=min(H,start+maxrows),M=(end-start)*W;
 for(int j=0;j<3;j++)for(int y=start;y<end;y++){
 const auto from=A+(max(0,min(H-1,y+j-1))*W*C);
 auto dest=col.data()+((y-start)*W*9+j*3)*C;
 for(int x=1;x<W-1;x++)memcpy(dest+x*9*C,from+(x-1)*C,3*C*sizeof(float));
 memcpy(dest,from,3*C*sizeof(float));
 memcpy(dest+9*(W-1)*C,from+(W-3)*C,3*C*sizeof(float));
 }
 float *block=B+start*W*K;
 cblas_sgemm(CblasRowMajor,CblasNoTrans,CblasTrans,M,K,C*9,1,col.data(),C*9,l.w.data(),C*9,0,block,K);
 for(int m=0;m<M;m++)if(i==33){
 for(int k=0;k<48;k++)block[m*48+k]+=l.b[k];
 }else{
 float * __restrict dst=block+m*64;const float * __restrict a=l.a.data(),* __restrict b=l.b.data();
 for(int k=0;k<64;k++){float t=dst[k]+b[k];dst[k]=t<0?t*a[k]:t;}
 }
 }
 swap(buf1,buf2);}
 out.resize(w*h*48);
 for(int y=0;y<h;y++)for(int x=0;x<w;x++){
 auto p_in=img.data()+(y*w+x)*3;auto p=buf1.data()+((y+12)*W+x+12)*48;
 for(int j=0;j<4;j++)for(int i=0;i<4;i++)for(int c=0;c<3;c++)out[((y*4+j)*w*4+x*4+i)*3+c]=min(255.f,max(0.f,p_in[c]+p[16*c+4*j+i]*255+.5f));
 }
 }
};
int main(int ac,char**av){if(ac!=3)return 1;int W=atoi(av[1]),H=atoi(av[2]);if(W<16||H<16||W>2048||H>2048)return 1;vector<unsigned char>img(W*H*3),out;SR sr;
 auto start=chrono::steady_clock::now();
 while(fread(img.data(),img.size(),1,stdin)){sr.pass(img,W,H,out);fwrite(out.data(),out.size(),1,stdout);fflush(stdout);fprintf(stderr,"Elapsed: %.2f\n",chrono::duration<double>(chrono::steady_clock::now()-start).count());}
}
