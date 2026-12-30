// Secondary axial impact replay. Host only. N, g, ms, mm.
// The input is the wheel reaction required by a rigidly seated trajectory.
// This is one-way excitation: subsequent contact changes do not feed MuJoCo.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>

API int wheel_response(const double* input, int n, double dt, int steps,
                       double mass, double k, double zeta, double load,
                       double rate, double gap, double* peaks, double* trace) {
    if (!input || !peaks || n<1 || steps<1 || !(dt>0 && mass>0 && k>0 && gap>0)
        || !(zeta>=0 && load>=0 && rate>=0)) return 0;
    const double h=dt/steps;
    const double c=2*zeta*std::sqrt(mass*k);
    if (h*std::sqrt((k+rate)/mass)>.25 || h*c/mass>.5) return 0;
    double x=0, v=0;
    // Travel outward is positive. x=0 is steady preload equilibrium.
    // Both contacts are unilateral. Clip rebound damping to prevent adhesion.
    for (int j=0;j<10;++j) peaks[j]=0;
    for (int i=0;i<n;++i) {
        const double from=(i==0 ? 0 : input[i-1]);
        if (!std::isfinite(input[i])) return 0;
        for (int s=1;s<=steps;++s) {
            const double t=(i*dt+s*h);
            const double drive=from+(input[i]-from)*s/steps;
            const double seat=(load-k*x > 0 ? std::max(0., load-k*x-c*v) : 0.);
            const double coil=std::max(0., load+rate*x);
            const double stop=(x>gap ? std::max(0., k*(x-gap)+c*v) : 0.);
            const double outer=stop+coil;
            const double net=seat-outer;
            if (seat>peaks[0]) { peaks[0]=seat; peaks[7]=t; }
            if (outer>peaks[1]) { peaks[1]=outer; peaks[8]=t; }
            peaks[2]=std::min(peaks[2],x);
            peaks[3]=std::max(peaks[3],x);
            peaks[4]=std::max(peaks[4],std::abs(net));
            peaks[5]=std::max(peaks[5],stop);
            peaks[6]=std::max(peaks[6],coil);
            peaks[9]=std::max(peaks[9],std::abs(v));
            if (trace) {
                const double row[]={t,drive,x,v,seat,coil,stop,net};
                std::copy(row,row+8,trace);
                trace+=8;
            }
            // Semi-implicit Euler, velocity in mm/ms.
            v+=h*(drive+net)/mass;
            x+=h*v;
        }
    }
    return std::isfinite(x) && std::isfinite(v);
}
