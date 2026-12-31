// Compact-board routing on a 0.25 mm lattice. All coordinates in robot mm.
// Through-hole endpoints let each route start on any signal layer.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <vector>
#include <queue>
#include <tuple>
#include <string>
#include <iostream>
using namespace std;
constexpr int W=1160,H=348,N=W*H;
constexpr double scale=4;
int X(int p){return p%W;}
int Y(int p){return (p/W)%H;}
int Z(int p){return p/N;}
int point(double x,double y){return lround((x+155)*scale)+W*lround((y+43.5)*scale);}
double xval(int p){return X(p)/scale-155;}
double yval(int p){return Y(p)/scale-43.5;}
struct Disk{int net,layer;double x,y,r;};
vector<Disk> objects;
unsigned char blocked[N*3],bore[N],cost[N*3];
int best[N*3],prev_node[N*3];
void mask(int net,double w){
    fill(blocked,blocked+3*N,0);fill(bore,bore+N,0);fill(cost,cost+3*N,0);
    for(auto d:objects){
        bool other=d.net!=net;
        // PTH and NPTH centers remain unavailable to vias even on the same net.
        if(!other && d.layer>=0)continue;
        double t=d.r+.26+w/2,via=d.r+.50+.26;
        int c=point(d.x,d.y),b=ceil((max(t,via)+.36)*scale);
        for(int y=max(0,Y(c)-b);y<=min(H-1,Y(c)+b);++y)
        for(int x=max(0,X(c)-b);x<=min(W-1,X(c)+b);++x){
            int p=x+y*W;
            double dx=xval(p)-d.x,dy=yval(p)-d.y,dist=dx*dx+dy*dy;
            if(dist<via*via)bore[p]=1;
            if(!other || dist>(t+.35)*(t+.35))continue;
            for(int l=0;l<3;l++)if(d.layer<0||d.layer==l){
                if(dist<t*t)blocked[p+l*N]=1;
                else cost[p+l*N]=3;
            }
        }
    }
    for(int p=0;p<N;p++){
        double x=xval(p),y=abs(yval(p));
        double edge=min({x+153.,132.-x,43.-y,43.+132.-x-y-2.});
        if(edge<.85)bore[p]=1;
        if(edge<.5+w/2)blocked[p]=blocked[p+N]=blocked[p+2*N]=1;
    }
}
vector<int> path(int a,int b,int layers,double w,int plane){
    fill(best,best+3*N,100000000);
    using Entry=tuple<int,int,int>;
    priority_queue<Entry,vector<Entry>,greater<Entry>> q;
    auto put=[&](int p,int f,int c){
        if(c>=best[p]||blocked[p])return;
        best[p]=c;prev_node[p]=f;
        int dx=abs(X(b)-X(p)),dy=abs(Y(b)-Y(p));
        q.emplace(c+10*max(dx,dy)+4*min(dx,dy),c,p);
    };
    for(int l=0;l<layers;l++)if(plane<0 || l==plane)put(a+l*N,-1,0);
    while(!q.empty()){
        auto [key,c,p]=q.top();q.pop();
        if(c>best[p])continue;
        if(p%N==b){
            vector<int> out;
            while(p>=0){out.push_back(p);p=prev_node[p];}
            reverse(out.begin(),out.end());return out;
        }
        for(int d:{1,-1,W,-W,W+1,W-1,-W+1,-W-1}){
            int penalty=prev_node[p]>=0 && p-prev_node[p]!=d ? 19:0;
            bool diagonal=abs(d)!=1 && abs(d)!=W;
            // Leave the outer power pours continuous where In2 can take a signal.
            int split_plane = w < .4 && Z(p)!=2 ? 3 : 0;
            put(p+d,p,c+penalty+(diagonal?14:10)+cost[p+d]+split_plane);
        }
        if(!bore[p%N] && layers==3)for(int l=0;l<layers;l++)
            if(l!=Z(p))put(p%N+l*N,p,c+420);
    }
    return {};
}
int main(){
    int np,ne;cin>>np>>ne;
    for(int j=0;j<np;j++){
        Disk d;d.layer=-1;cin>>d.net>>d.x>>d.y>>d.r;objects.push_back(d);
    }
    for(int j=0;j<ne;j++){
        int net,plane;double x,y,u,v,w;cin>>net>>x>>y>>u>>v>>w>>plane;
        mask(net,w);
        auto pts=path(point(x,y),point(u,v),w>=1.?2:3,w,plane);
        cout<<j;
        for(int i=0;i<int(pts.size());i++){
            int p=pts[i];double gx=xval(p),gy=yval(p);
            if(i&&Z(p)!=Z(pts[i-1]))objects.push_back({net,-1,gx,gy,.50});
            objects.push_back({net,Z(p),gx,gy,w/2});
            if(!i || i+1==pts.size() || p-pts[i-1]!=pts[i+1]-p)
                cout<<" "<<gx<<" "<<gy<<" "<<Z(p);
        }
        cout<<endl;
    }
}
