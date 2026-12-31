// Compiled with the shipping main loop. Do not assert a particular outcome
// after the fault. Record the actual pad/request state for the Python checks.
namespace sim {
static void cleanBB(unsigned hz=136000,unsigned fraction=0,unsigned latency=40){
    slow=SlowClock{};
    slow.hz=hz;slow.phase=fraction;slow.latency=latency;
    RTCCNTL=RtcRegs{};
}
static void activeBB(){
    assert(ready && !guardRTC.failed && !guardRTC.active && b.isr);
    for(int i=0;i<55;i++)period();
    send(INSPECTED);period();send(ARM);period();
    for(int i=0;i<17;i++){send(DRIVE,-600);period();}
    assert(ctl.active() && b.enable && !b.inhibit && guardRTC.active);
    assert(!slow.writable && (RTCCNTL.wdt_config0.val>>31)==1 && slow.feeds>160);
}
static void powerCycleTest(const std::string& test){
    cleanBB();
    if(test=="warm")slow.reason=3;
    if(test=="reset")slow.reason=RTCWDT_RTC_RESET;
    if(test=="foreign")RTCCNTL.wdt_config0.val.value=1u<<31;
    if(test=="bootloader")RTCCNTL.wdt_config0.val.value=1u<<12;
    if(test=="wrong_clock")RTCCNTL.clk_conf.ana_clk_rtc_sel=1;
    if(test=="delay")slow.fuse=1;
    if(test=="zero")slow.cal=0;
    if(test=="short")slow.cal=(5u<<19)-1;
    if(test=="long")slow.cal=(10u<<19)+1;
    if(test=="ignore")slow.ignore=true;
    const auto initial=RTCCNTL.wdt_config0.val.value;
    boot(0,0);
    assert(!ready && !slow.writable && slow.feeds==0);
    assert(RTCCNTL.wdt_config0.val==initial);
    // Send valid traffic, including new inspection and ARM requests, after
    // a failed startup. No boot failure should be clearable via the network.
    Frame subscribe{};subscribe.version=2;subscribe.mode=3;udp.queue(subscribe);
    for(int i=0;i<60;i++)period();
    b.start=b.us;b.record=true;
    for(auto mode:{INSPECTED,ARM,DRIVE,STOP,INSPECTED,ARM,DRIVE}){
        send(mode);period();
        assert(!b.enable && b.inhibit && !slow.feeds && !b.publications);
    }
    std::printf("%s,%u,0,0,0,0,-1,-1,-1,-1,-1,0,1,0,0,0,0,0\n",test.c_str(),slow.hz);
}
static void faultBB(const std::string& kind,unsigned phase,unsigned hz,unsigned latency,unsigned lag=0){
    cleanBB(hz,(phase*9959u)%1000000,latency);
    boot(0,phase);
    activeBB();
    if(kind=="expiry")while(uint32_t(millis()-ctl.last)<150)period();
    else send(DRIVE,kind=="brake"?500:-600);
    b.start=b.us;b.record=true;
    inputs();loop();
    assert(b.enable && b.lastOn>=0 && b.inhibit==(kind=="brake"));
    const int64_t began=b.us;
    const int64_t due=std::min<uint64_t>(driveWindow.liveEnd,b.start+b.lastOn+19000);
    if(lag)b.step(lag);
    auto feedCount=slow.feeds;
    b.masked=true;MCPWM0.frozen=true;
    if(kind=="no_rc" || kind=="only_rc")slow.broken=true;
    if(kind=="only_rc" || kind=="counter_live")MCPWM0.frozen=false;
    if(kind=="pads")slow.padsHeld=true;
    if(kind=="frozen_time"){b.masked=false;slow.frozenTime=b.us;}
    if(kind=="register"){b.masked=false;RTCCNTL.wdt_config1.value^=1;}
    if(kind=="mux"){b.masked=false;RTCCNTL.clk_conf.ana_clk_rtc_sel=1;}
    if(kind=="serviced")b.masked=false;
    if(kind=="fault"){b.masked=false;bridgeFell();}
    if(kind=="stuck_cut"){
        // Even selecting the GPIO latches fails to yield safe pad readback.
        b.masked=false;b.staticEN=true;b.staticOE=false;bridgeFell();
    }
    if(kind=="stop"){
        b.masked=false;MCPWM0.frozen=false;
        Frame stop{};stop.version=2;stop.mode=STOP;udp.queue(stop);
    }
    bool reset=false;
    try{
        if(kind=="stop"){inputs();loop();}
        b.step(40000);
    }catch(const RtcReset&){reset=true;}
    const int64_t release=b.firstOff<0?-1:int64_t(b.start)+b.firstOff-began;
    const int64_t resetUs=reset?int64_t(slow.event)-began:-1;
    const int64_t lastFeed=int64_t(slow.fed)-began;
    unsigned rises=0;
    for(const auto &e:b.events)if(e.name=="EN" && e.value)++rises;
    std::printf("%s,%u,%u,%u,%u,%u,%lld,%lld,%lld,%lld,%lld,%u,%u,%u,%u,%u,%u,%u\n",
        kind.c_str(),hz,phase,latency,unsigned(ready),guardRTC.hold,
        (long long)(began-b.start),(long long)(due-began),(long long)lastFeed,
        (long long)resetUs,(long long)release,unsigned(b.enable),unsigned(b.inhibit),
        slow.feeds-feedCount,rises,unsigned(guardRTC.failed),unsigned(permit.tripped),lag);
    assert(!slow.writable);
}
static int rtcTrials(){
    for(const char *test:{"warm","reset","foreign","bootloader","wrong_clock","delay","zero","short","long","ignore"})
        powerCycleTest(test);
    for(unsigned p=0;p<1000;p+=10){
        for(unsigned hz:{108800u,122400u,136000u,149600u,163200u})
            for(unsigned latency:{0u,40u,250u})
                for(const char *s:{"halt_all","expiry","brake"})faultBB(s,p,hz,latency);
        for(const char *s:{"no_rc","only_rc","counter_live","pads","frozen_time","register",
                            "mux","serviced","fault","stuck_cut","stop"})
            faultBB(s,p,136000,40);
    }
    // Interrupts continue for a while after publication. Sweep the point
    // at which the task, interrupt and PWM timebase finally stop together.
    for(unsigned p=0;p<1000;p+=50){
        for(unsigned lag=100;lag<=20000;lag+=100){
            faultBB("halt_all",p,108800,250,lag);
            if(lag<=5000)faultBB("expiry",p,108800,250,lag);
        }
    }
    return 0;
}
} // namespace sim
