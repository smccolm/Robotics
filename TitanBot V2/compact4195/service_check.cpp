// Local geometry kernel for check_service.py. mm. Build with C++17, no fast math.
#include <algorithm>
#include <array>
#include <cmath>
#include <vector>
#include <memory>
#include <numeric>
#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C"
#endif
using namespace std;
struct V {
    double x,y,z;
    double operator[](int i)const{return i==0?x:i==1?y:z;}
    V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
    V operator*(double k)const{return {x*k,y*k,z*k};}
    double dot(V b)const{return x*b.x+y*b.y+z*b.z;}
    V cross(V b)const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
    double sq()const{return dot(*this);}
};
V low(V a,V b){return {min(a.x,b.x),min(a.y,b.y),min(a.z,b.z)};}
V high(V a,V b){return {max(a.x,b.x),max(a.y,b.y),max(a.z,b.z)};}
struct Box{
    V lo{1e6,1e6,1e6},hi{-1e6,-1e6,-1e6};
    void add(V a){lo=low(lo,a);hi=high(hi,a);}
    Box shifted(V a)const{return {lo+a,hi+a};}
    double gap(Box b)const{return high({},high(lo-b.hi,b.lo-hi)).sq();}
};
struct Tri{V a,b,c;};
struct Node{
    Box box;
    int start,end,left=0,right=0;
};
struct Mesh {
    vector<Tri> tri;
    vector<Node> nodes;
    V shift{},travel{};
    int build(int a,int b){
        int k=int(nodes.size());
        Node node{{},a,b};
        for(int i=a;i<b;i++){
            node.box.add(tri[i].a);node.box.add(tri[i].b);node.box.add(tri[i].c);
        }
        nodes.push_back(node);
        if(b-a>8){
            V d=node.box.hi-node.box.lo;
            int j=d.x>d.y?0:1;
            if(d.z>d[j]) j=2;
            int m=(a+b)/2;
            nth_element(tri.begin()+a,tri.begin()+m,tri.begin()+b,[j](Tri x,Tri y){
                return (x.a+x.b+x.c)[j]<(y.a+y.b+y.c)[j];
            });
            node.left=build(a,m);
            node.right=build(m,b);
            nodes[k]=node;
        }
        return k;
    }
};
static vector<Mesh> meshes;
API void clear_meshes(){meshes.clear();}
API void add_mesh(const V* pts,const int* ix,int count){
    Mesh m;
    m.tri.reserve(count);
    for(int i=0;i<3*count;i+=3)m.tri.push_back({pts[ix[i]],pts[ix[i+1]],pts[ix[i+2]]});
    m.build(0,count);
    meshes.push_back(move(m));
}

// Continuous SAT for pure translation. Intersect the time windows on all
// face and edge axes. Coplanar sliding and a touch at the end are not crossings.
bool hit(Tri p,Tri q,V d,double& t){
    double lo=0,hi=1;
    auto axis=[&](V n){
        double l=n.sq();
        if(l<1e-21)return true;
        double a=n.dot(p.a),b=n.dot(p.b),c=n.dot(p.c);
        double e=n.dot(q.a),f=n.dot(q.b),g=n.dot(q.c);
        double u=min({e,f,g})-max({a,b,c}),v=max({e,f,g})-min({a,b,c});
        double w=n.dot(d),eps=1e-6*sqrt(l);
        if(abs(w)<1e-11)return u<-eps && v>eps;
        if(w<0)swap(u,v);
        lo=max(lo,u/w);hi=min(hi,v/w);
        return lo<=hi+1e-10;
    };
    V e[]={p.b-p.a,p.c-p.b,p.a-p.c},f[]={q.b-q.a,q.c-q.b,q.a-q.c};
    V n=e[0].cross(e[1]),m=f[0].cross(f[1]);
    if(n.sq()<1e-21||m.sq()<1e-21||!axis(n)||!axis(m))return false;
    for(V a:e)for(V b:f)if(!axis(a.cross(b)))return false;
    if(n.cross(m).sq()<1e-16*n.sq()*m.sq()){
        for(V a:e)if(!axis(a.cross(n)))return false;
        for(V b:f)if(!axis(b.cross(m)))return false;
    }
    t=(lo+hi)/2;
    return hi>1e-5 && lo<.99999;
}
bool sweep(const Mesh& a,int ia,const Mesh& b,int ib,V offset,V d,double& time){
    const Node& x=a.nodes[ia];const Node& y=b.nodes[ib];
    Box r=x.box.shifted(offset);
    if(Box{low(r.lo,r.lo+d),high(r.hi,r.hi+d)}.gap(y.box)>1e-12)return false;
    if(x.left&&(!y.left||(x.end-x.start>y.end-y.start)))
        return sweep(a,x.left,b,ib,offset,d,time)||sweep(a,x.right,b,ib,offset,d,time);
    if(y.left)return sweep(a,ia,b,y.left,offset,d,time)||sweep(a,ia,b,y.right,offset,d,time);
    for(int i=x.start;i<x.end;i++){
        Tri p=a.tri[i]; p.a=p.a+offset;p.b=p.b+offset;p.c=p.c+offset;
        for(int j=y.start;j<y.end;j++)if(hit(p,b.tri[j],d,time))return true;
    }
    return false;
}
struct Result{double i,j,gap;};
API int rigid(const V* pos,const V* moves,Result* out){
    int k=0;
    for(int i=0;i<int(meshes.size());i++){
        if(!moves[i].sq())continue;
        for(int j=0;j<int(meshes.size());j++){
            if(j<=i&&moves[j].sq())continue;
            V delta=moves[i]-moves[j];
            double t;
            if(delta.sq()&&sweep(meshes[i],0,meshes[j],0,pos[i]-pos[j],delta,t))
                out[k++]={double(i),double(j),t};
        }
    }
    return k;
}

double seg(V a,V b,V c,V d){
    V u=b-a,v=d-c,w=a-c;
    double x=u.sq(),y=u.dot(v),z=v.sq(),s=u.dot(w),t=v.dot(w);
    double det=x*z-y*y;
    double r=det>1e-18?clamp((y*t-z*s)/det,0.,1.):0.;
    double q=z>1e-18?clamp((t+y*r)/z,0.,1.):0.;
    if(x>1e-18)r=clamp((y*q-s)/x,0.,1.);
    return (w+u*r-v*q).sq();
}
double distance2(V a,V b,Tri p){
    V u=p.b-p.a,v=p.c-p.b,w=p.a-p.c,n=u.cross(v);
    double answer=min({seg(a,b,p.a,p.b),seg(a,b,p.b,p.c),seg(a,b,p.c,p.a)});
    if(n.sq()<1e-22)return answer;
    auto inside=[&](V x){
        return u.cross(x-p.a).dot(n)>=0 && v.cross(x-p.b).dot(n)>=0 && w.cross(x-p.c).dot(n)>=0;
    };
    double s=n.dot(a-p.a),t=n.dot(b-p.a);
    if(s*t<0&&inside(a+(b-a)*(s/(s-t))))return 0;
    if(inside(a))answer=min(answer,s*s/n.sq());
    if(inside(b))answer=min(answer,t*t/n.sq());
    return answer;
}
double near_mesh(V a,V b,Box box,const Mesh& m,int k,double best){
    const Node& n=m.nodes[k];
    if(best==0||box.gap(n.box)>=best)return best;
    if(n.left){
        best=near_mesh(a,b,box,m,n.left,best);
        return near_mesh(a,b,box,m,n.right,best);
    }
    for(int i=n.start;i<n.end&&best>0;i++)best=min(best,distance2(a,b,m.tri[i]));
    return best;
}
struct Span{V a,b;Box bounds;double s,e;};
struct Cable{vector<Span> spans; Box box;};
API int gaps(const V* shifts,int count,const V* pts,const int* sizes,const double* radii,
             const int* moving,double search,Result* out){
    vector<Cable> w(count);
    for(int i=0;i<count;i++){
        double s=0;
        for(int j=1;j<sizes[i];j++){
            V a=pts[j-1],b=pts[j];
            double e=s+sqrt((b-a).sq());
            if(e>s+1e-8){
                w[i].spans.push_back({a,b,{low(a,b),high(a,b)},s,e});
                w[i].box.add(a);w[i].box.add(b);
            }
            s=e;
        }
        pts+=sizes[i];
    }
    int k=0;
    for(int i=0;i<count;i++){
        const Cable& a=w[i];
        double maxD=radii[i]+search;
        for(int j=0;j<int(meshes.size());j++){
            if(!moving[i]&&!moving[count+j])continue;
            const auto& m=meshes[j];V p=shifts[j];
            double best=maxD*maxD;
            if(a.box.gap(m.nodes[0].box.shifted(p))>=best)continue;
            for(auto& s:a.spans){
                best=near_mesh(s.a-p,s.b-p,s.bounds.shifted(p*(-1)),m,0,best);
                if(best==0)break;
            }
            if(best<maxD*maxD)out[k++]={double(i),double(count+j),sqrt(best)-radii[i]};
        }
        for(int j=i;j<count;j++){
            if(!moving[i]&&!moving[j])continue;
            const Cable& b=w[j];
            double sum=radii[i]+radii[j],limit=(sum+search)*(sum+search);
            if(a.box.gap(b.box)>=limit)continue;
            double best=limit;
            for(auto& s:a.spans){
                if(s.bounds.gap(b.box)>=best)continue;
                for(auto& t:b.spans){
                    if(i==j && t.s-s.e<sum*2)continue;
                    if(s.bounds.gap(t.bounds)<best)best=min(best,seg(s.a,s.b,t.a,t.b));
                }
            }
            if(best<limit)out[k++]={double(i),double(j),sqrt(best)-sum};
        }
    }
    return k;
}

// Local contact corrections for the motion solver. The acceptance sweep
// still checks entire capsule segments against triangles independently.
V project(V x,Tri p){
    V u=p.b-p.a,v=p.c-p.b,w=p.a-p.c,n=u.cross(v);
    if(n.sq()>1e-20&&u.cross(x-p.a).dot(n)>=0&&v.cross(x-p.b).dot(n)>=0&&w.cross(x-p.c).dot(n)>=0)
        return n*(n.dot(x-p.a)/n.sq());
    auto line=[](V y,V d){return y-d*clamp(y.dot(d)/max(1e-20,d.sq()),0.,1.);};
    V a=line(x-p.a,u),b=line(x-p.b,v),c=line(x-p.c,w);
    if(a.sq()>b.sq())a=b;
    return a.sq()<c.sq()?a:c;
}
void nearest(V x,const Mesh& m,int k,double& d,V& ans){
    auto& node=m.nodes[k];
    if(node.box.gap({x,x})>=d)return;
    if(node.left){
        nearest(x,m,node.left,d,ans);nearest(x,m,node.right,d,ans);return;
    }
    for(int i=node.start;i<node.end;++i){
        V h=project(x,m.tri[i]);
        if(h.sq()<d){ans=h;d=h.sq();}
    }
}
// Reject whole 16-point blocks before point-to-triangle tests.
API void correct(const V* shifts,const V* p,int n,const double* sizes,V* delta){
    for(int start=0;start<n;start+=16){
        int end=min(start+16,n);
        Box b;double d=0;
        for(int i=start;i<end;i++){b.add(p[i]);d=max(d,sizes[i]);delta[i]={};}
        for(int j=0;j<(int)meshes.size();++j){
            const auto& m=meshes[j];
            if(b.gap(m.nodes[0].box.shifted(shifts[j]))>d*d)continue;
            for(int i=start;i<end;i++){
                V offset{};double dist=sizes[i]*sizes[i];
                nearest(p[i]-shifts[j],m,0,dist,offset);
                if(dist>1e-15)delta[i]=delta[i]+offset*(sizes[i]/sqrt(dist)-1.);
            }
        }
    }
}
