// Fine-grid harness routing. The independent verifier works on triangle meshes.
#include <algorithm>
#include <cmath>
#include <queue>
#include <vector>
#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C"
#endif
using namespace std;
struct P{double x,y,z;};
struct Grid{
    int nx,ny,nz;
    int id(int i,int j,int k)const{return (i*ny+j)*nz+k;}
};
// Cast vertical rays through each individual solid, with a non-integral sampling
// origin. Union their interiors so overlapping CAD groups never cancel.
API void raster(Grid g,unsigned char* mask,const P* v,const int* f,int count){
    vector<pair<int,float>> hits;
    for(int m=0;m<count;++m,f+=3){
        auto a=v[f[0]],b=v[f[1]],c=v[f[2]];
        double d=(b.x-a.x)*(c.y-a.y)-(c.x-a.x)*(b.y-a.y);
        if(abs(d)<1e-11)continue;
        int x0=max(0,int(ceil(min({a.x,b.x,c.x})))),x1=min(g.nx-1,int(floor(max({a.x,b.x,c.x}))));
        int y0=max(0,int(ceil(min({a.y,b.y,c.y})))),y1=min(g.ny-1,int(floor(max({a.y,b.y,c.y}))));
        for(int x=x0;x<=x1;++x)for(int y=y0;y<=y1;++y){
            double u=((x-a.x)*(c.y-a.y)-(y-a.y)*(c.x-a.x))/d;
            double t=((b.x-a.x)*(y-a.y)-(b.y-a.y)*(x-a.x))/d;
            if(u>=0&&t>=0&&u+t<=1)
                hits.push_back({g.id(x,y,0),float(a.z+(b.z-a.z)*u+(c.z-a.z)*t)});
        }
    }
    sort(hits.begin(),hits.end());
    for(size_t i=0;i+1<hits.size();++i){
        if(hits[i].first!=hits[i+1].first)continue;
        int a=max(0,int(ceil(hits[i].second))),b=min(g.nz-1,int(floor(hits[i+1].second)));
        for(int k=a;k<=b;++k)mask[hits[i].first+k]=1;
        ++i;
    }
}
struct Item{float cost,travel;int i;bool operator<(Item b)const{return cost>b.cost;}};
API int route(Grid g,const float* field,float radius,const int* p,const int* end,int* path){
    static vector<float> cost;
    static vector<int> back;
    static vector<int> visited;
    for(int i:visited)cost[i]=1e30f;
    visited.clear();
    cost.resize(g.nx*g.ny*g.nz,1e30f);back.resize(cost.size());
    priority_queue<Item> q;
    int start=g.id(p[0],p[1],p[2]),goal=g.id(end[0],end[1],end[2]);
    cost[start]=0;visited.push_back(start);
    q.push({0,0,start});
    while(!q.empty()){
        auto cur=q.top();q.pop();
        int i=cur.i;
        if(cur.travel!=cost[i])continue;
        if(i==goal){
            int n=0;
            while(true){
                path[n++]=i;
                if(i==start)return n;
                if(n>=4095)return 0;
                i=back[i];
            }
        }
        int z=i%g.nz,y=i/g.nz%g.ny,x=i/(g.nz*g.ny);
        for(int a=-1;a<=1;a++)for(int b=-1;b<=1;b++)for(int c=-1;c<=1;c++){
            int u=x+a,v=y+b,w=z+c;
            if(u<=0||v<=0||w<=0||u>=g.nx-1||v>=g.ny-1||w>=g.nz-1)continue;
            int j=g.id(u,v,w);
            if(cost[j]<=cur.travel+0.99f)continue;
            float dist=sqrtf(float(a*a+b*b+c*c));
            float gap=field[j]-radius;
            float avoid=gap<0?30.f-20*gap:gap<.25f?2.5f:gap<.55f?.45f:gap<.8f?.12f:0.f;
            float next=cur.travel+dist*(1+avoid);
            if(next>=cost[j])continue;
            if(cost[j]>1e29f)visited.push_back(j);
            cost[j]=next;back[j]=i;
            int dx=u-end[0],dy=v-end[1],dz=w-end[2];
            int lo=min({abs(dx),abs(dy),abs(dz)}),hi=max({abs(dx),abs(dy),abs(dz)});
            float h=hi+.414214f*(abs(dx)+abs(dy)+abs(dz)-lo-hi)+.317837f*lo;
            q.push({next+1.23f*h,next,j});
        }
    }
    return 0;
}
// Sub-cell capsule distances for previously routed conductors.
API void lay(Grid g,float* field,const P* points,int count,float pitch,float r){
    for(int n=1;n<count;++n){
        P a=points[n-1],b=points[n];
        int d=int(ceil((r+1)/pitch));
        double x=b.x-a.x,y=b.y-a.y,z=b.z-a.z,div=max(x*x+y*y+z*z,1e-14);
        for(int i=max(0,int(min(a.x,b.x))-d);i<=min(g.nx-1,int(max(a.x,b.x))+d);++i)
        for(int j=max(0,int(min(a.y,b.y))-d);j<=min(g.ny-1,int(max(a.y,b.y))+d);++j)
        for(int k=max(0,int(min(a.z,b.z))-d);k<=min(g.nz-1,int(max(a.z,b.z))+d);++k){
            int ind=g.id(i,j,k);
            double t=clamp(((i-a.x)*x+(j-a.y)*y+(k-a.z)*z)/div,0.,1.);
            double u=i-a.x-x*t,v=j-a.y-y*t,w=k-a.z-z*t;
            field[ind]=min(field[ind],float(pitch*sqrt(u*u+v*v+w*w)-r));
        }
    }
}
