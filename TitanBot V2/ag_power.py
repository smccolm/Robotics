"""Paired DC corners, charge-balance sensitivity and cooling boundary for AG01."""
import sys
from itertools import product
from ag_profile import LOGIC,SERVO,LOCAL_LEAK
from compact_power import case,evidence
from compact_bus import LEAK
from design import OUT,table,save

HEAD="ocv_V servo_setting_V logic_setting_V servo_min_V logic_min_V bus_V main_A actuator_A upstream_W trip ms failures".split()


def corners(monitor_ohm=None):
    """Use the acceptance ceiling unless explicitly comparing monitor builds."""
    data=[]
    for name,res,sw,foil,end in (("typical",.1,.01,1.,.01),("adverse",.15,.02,.8,.02)):
        for v,s,l in product((10.5,10.8,11.1,11.125,11.2,11.4,12.,12.6),SERVO,LOGIC):
            params={} if monitor_ohm is None else {"monitor_ohm":monitor_ohm(foil)}
            row=case(v,s,l,pack=res,contact=sw,foil=foil,servo_contact=end,**params)
            data.append([name,*row])
    return data


def sweep():
    data=corners()
    table(OUT/"ag-dc.csv",["path",*HEAD],data)
    # Use an exact power balance in the defined 85% scenario. No transfer
    # of TI's larger test board thermal resistance to a smaller island.
    led=3*(max(SERVO)-.9)/489
    amps=3+led+3*(max(SERVO)/9800+1e-6)+2*LEAK+3*LOCAL_LEAK
    loss=[]
    for name,rail,current in (("logic",max(LOGIC),1.54),("servo",max(SERVO),amps),("mission",max(SERVO),1.45+led+2*LEAK+3*LOCAL_LEAK)):
        for eff,ambient in product((.85,.9,.93),(25,45,60)):
            heat=rail*current*(1/eff-1)
            loss.append([name,current,6-current,eff,heat,ambient,(125-ambient)/heat])
    table(OUT/"ag-cooling.csv","rail load_A nominal_spare_A efficiency loss_W ambient_C max_theta_C_W".split(),loss)
    # Unknown compensation and nonlinear loads. Hold regulator current flat
    # for delay_us under a load step. This tests C*dV/dt only, not stability.
    full=[r for r in data if r[0]=="adverse" and r[1]>=11.2]
    assert all(not r[-1] for r in full)
    lower=min(r[4] for r in full)
    transient=[]
    for delta,cap,delay in product((.5,1.5,3.),(25,50,75),(0,.5,1,2,4,8)):
        dv=delta*(.010+delay/cap)
        transient.append([delta,cap,delay,lower-dv,max(SERVO)+dv,int(lower-dv>=4.8 and max(SERVO)+dv<=5.5)])
    table(OUT/"ag-step.csv","step_A effective_uF delay_us falling_V rising_V inside".split(),transient)
    result=dict(servo=SERVO,logic=LOGIC,adverse_11V2_up=len(full),adverse_servo=lower,
                adverse_logic=min(r[5] for r in full),peak_A=max(r[7] for r in full),
                actuator_A=max(r[8] for r in full),peak_servo_load_A=amps,
                step_cases=len(transient),step_within=sum(t[-1] for t in transient),
                nominal=case(11.4,SERVO[1],LOGIC[1]),fixed=case(11.4,5.04,5.),
                trips=sum(bool(r[-1]) for r in data))
    save("ag-power.json",result)
    print(result,flush=True)


if __name__=="__main__":
    sweep()
    if "--report" in sys.argv:
        evidence("ag")
