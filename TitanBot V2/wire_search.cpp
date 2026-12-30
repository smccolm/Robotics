// Weighted A* over the solid and previously laid cable distance fields.
// Costs favor a straight run, a generous working gap and short paths, in that order locally.
#include <cmath>
#include <algorithm>
#include <queue>
#include <vector>
#include <cstdint>
#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C"
#endif

struct State {
    float cost, paid;
    int i;
    bool operator<(const State& b) const {
        return cost == b.cost ? i > b.i : cost > b.cost;
    }
};

API int route(const int* dim, const float* space, const float* cable, float radius,
              float pitch, const int* a, const int* b, int* result, int capacity) {
    const int sx=dim[1]*dim[2], sy=dim[2], size=dim[0]*sx;
    auto encode=[&](const int* p) {return p[0]*sx+p[1]*sy+p[2];};
    const int src=encode(a), dest=encode(b);
    static std::vector<float> best;
    static std::vector<int> prev, touched;
    if (int(best.size())!=size) {best.assign(size,1e9f);prev.resize(size);}
    else for(int i:touched) best[i]=1e9f;
    touched.clear();
    std::priority_queue<State> q;
    q.push({0,0,src});
    best[src]=0; prev[src]=-1; touched.push_back(src);
    while(!q.empty()){
        auto cur=q.top(); q.pop();
        int i=cur.i;
        if(cur.paid>best[i]) continue;
        if(i==dest){
            int n=0;
            while(i>=0 && n<capacity){result[n++]=i; i=prev[i];}
            return i<0 ? n : -1;
        }
        if(touched.size()>1400000) return -2;
        int x=i/sx,y=(i%sx)/sy,z=i%sy;
        for(int u=-1;u<=1;u++)for(int v=-1;v<=1;v++)for(int w=-1;w<=1;w++){
            int j=i+u*sx+v*sy+w;
            if(i==j || x+u<=0 || y+v<=0 || z+w<=0 ||
               x+u>=dim[0]-1 || y+v>=dim[1]-1 || z+w>=dim[2]-1)continue;
            if(best[j]<=cur.paid)continue;
            int dx=x+u-b[0],dy=y+v-b[1],dz=z+w-b[2];
            float h=std::sqrt(float(dx*dx+dy*dy+dz*dz));
            float room=std::min(space[j]-radius-.16f,cable[j]-radius);
            if(room<.10f && j!=dest)continue;
            float step=std::sqrt(float(u*u+v*v+w*w));
            float cost=cur.paid+step*(1.f+.37f/(.2f+std::max(0.f,room)));
            if(prev[i]!=-1 && i-prev[i]!=j-i) cost+=3.8f;
            if(cost>=best[j])continue;
            if(best[j]>1e8f)touched.push_back(j);
            prev[j]=i; best[j]=cost;
            q.push({cost+1.45f*h,cost,j});
        }
    }
    return 0;
}

// Sample each face on a triangular lattice including edges. Keep thin sheet
// obstacles even when the walls would fall between scan lines.
API void surface(const int* dim, std::uint8_t* mask, const double* vertices, int n) {
    for(int t=0;t<n;t++,vertices+=9){
        double u[3],v[3],d2=0;
        for(int k=0;k<3;++k){
            u[k]=vertices[k+3]-vertices[k]; v[k]=vertices[k+6]-vertices[k];
            d2+=u[k]*u[k]+v[k]*v[k];
        }
        int m=1+int(std::sqrt(d2)*2.5);
        for(int i=0;i<=m;i++)for(int j=0;j<=m-i;j++){
            int p[3];
            for(int k=0;k<3;++k)p[k]=int(vertices[k]+(i*u[k]+j*v[k])/m+.5);
            if(p[0]>=0 && p[0]<dim[0] && p[1]>=0 && p[1]<dim[1] && p[2]>=0 && p[2]<dim[2])
                mask[(p[0]*dim[1]+p[1])*dim[2]+p[2]]=1;
        }
    }
}
