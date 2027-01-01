// Sensitivity model, not a measured torque curve. Replay identical command
// duty through the same DRV8833 bridge on a common 5 V bus and the 3V3 datum.
#include "firmware/dual.h"
#include <array>
#include <cstdio>
#include <cassert>
#include <algorithm>
using namespace q4195;
struct Station {
    Wheel w;
    double rpm=0, shaft=0, load=0, temp=30, duty=0;
    int raw=0, hub=0;
};
int main(){
    const char *label[]={"straight","strafe","pivot","crawl"};
    const int pattern[][4]={{1,1,1,1},{1,-1,-1,1},{-1,1,-1,1},{1,1,1,1}};
    puts("drive,pattern,free_rpm,lash_deg,mean_loaded_rpm,max_VM_A,peak_case_C,stop_ms,max_unseen_mm,tracking_faults");
    for(int type=0;type<3;type++)for(int mode=0;mode<4;mode++)
    for(int speed:{86,129,155})for(int gap:{2,5,9}){
        const bool lee=type==2;
        if(!lee && speed!=155)continue;
        const double vm=type==0?3.3:5;
        const double freeRPM=lee?speed:(type==0?133:206.67);
        const double stall=lee?.6:(type==0?1.12:1.30);
        const double idle=lee?.075:.155;
        const double timeConstant=.062;
        const double drag=mode==1?.14:.09;
        double peak=0,avg=0,heat=30,greatest=0;
        int failed=0,stop=0,samples=0;
        std::array<Station,4> axes{};
        for(int tick=0;tick<6000;tick++){
            int phase=tick%300, dir=phase<120?1:phase<150?0:phase<270?-1:0;
            double total=0;
            float request[4];
            for(int j=0;j<4;j++)request[j]=dir*pattern[mode][j]*(mode==3?.23f:.64f);
            const float budget=lee?scaleDrive(request,11.6f,2.f):1.f;
            for(int j=0;j<4;j++){
                auto &a=axes[j];
                const double target=budget*request[j];
                a.duty+=std::clamp(target-a.duty,-.048,.048);
                a.w.drive(a.duty,tick*10);
                double d=lee?a.w.duty():a.duty;
                double scale=.95+j/30.;
                double current=std::min(stall,stall*fabs(d-a.rpm/(freeRPM*scale))+idle*fabs(d));
                total+=current*fabs(d);
                a.temp+=.01*(current*current*vm/stall-(a.temp-30)/32)/5;
                heat=std::max(heat,a.temp);
                double req=freeRPM*scale*copysign(std::max(0.,fabs(d)-drag),d);
                a.rpm+=(req-a.rpm)*(1-exp(-.01/timeConstant));
                a.shaft+=a.rpm*.06;
                a.load=std::clamp(a.load,a.shaft-gap/2.,a.shaft+gap/2.);
                int m=lround(a.shaft*576/360), h=lround(a.load*64/360);
                if(lee && !a.w.update(m-a.raw,h-a.hub,tick*10))++failed;
                a.raw=m;
                a.hub=h;
                greatest=std::max(greatest,fabs(a.load-a.shaft)*M_PI/6.);
                if(phase%150>=60 && phase%150<120){avg+=fabs(a.rpm);++samples;}
                if(dir==0 && fabs(a.rpm)>5)stop=std::max(stop,(phase%150-119)*10);
            }
            peak=std::max(peak,total);
        }
        printf("%s,%s,%.2f,%d,%.3f,%.4f,%.2f,%d,%.3f,%d\n",
           type==0?"3777@3.3":lee?"4195@5":"3777@5",label[mode],freeRPM,gap,avg/samples,peak,heat,stop,greatest,failed);
        assert(!failed && stop<=300 && peak<2.5);
    }
}
