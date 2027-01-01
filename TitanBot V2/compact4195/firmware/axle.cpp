// ATtiny1616, 20 MHz factory oscillator divided by two.
#include <avr/io.h>
#include <avr/interrupt.h>
#include <avr/cpufunc.h>
#include <avr/wdt.h>
#include <util/delay.h>
#include <util/atomic.h>
#include "hub.h"
using namespace q4195;

// Rotor edges continue during Hall conversion, software I2C and UART output.
static volatile uint16_t counts[2];
static volatile uint8_t state[2], faults[2];
static uint8_t motor1(){
    uint8_t p=VPORTC.IN;
    return ((p>>3)&1)|((p>>1)&2);
}
static inline void motor(uint8_t i,uint8_t p){
    int8_t d=edge(state[i],p);
    state[i]=p;
    if(d==2)faults[i]=1;
    else counts[i]+=d;
}
ISR(PORTA_PORT_vect){
    PORTA.INTFLAGS=PIN4_bm|PIN5_bm;
    motor(0,(VPORTA.IN>>4)&3);
}
ISR(PORTC_PORT_vect){
    PORTC.INTFLAGS=PIN2_bm|PIN3_bm;
    motor(1,motor1());
}

// Each same-address device has a dedicated four-wire lead, pulled up on AX.
// Never drive a high. A held line times out instead of blocking the frame.
struct Bus {
    PORT_t &port;
    uint8_t sda,scl;
    bool ok=true;
    static constexpr uint8_t addr=0x35<<1;
    void init(){
        port.DIRCLR=sda|scl;
        port.OUTCLR=sda|scl;
    }
    void clock(){
        port.DIRCLR=scl;
        for(uint8_t n=0;n<40;n++)if(port.IN&scl)return;
        ok=false;
    }
    void start(){
        port.DIRCLR=sda;
        _delay_us(3);
        clock();
        _delay_us(4);
        if(!(port.IN&sda))ok=false;
        port.DIRSET=sda;
        _delay_us(4);
        port.DIRSET=scl;
    }
    bool stop(){
        port.DIRSET=sda;
        _delay_us(4);
        clock();
        _delay_us(4);
        port.DIRCLR=sda;
        _delay_us(5);
        return ok && (port.IN&sda);
    }
    bool bit(bool high){
        if(high)port.DIRCLR=sda;
        else port.DIRSET=sda;
        _delay_us(4);
        clock();
        _delay_us(4);
        bool value=port.IN&sda;
        port.DIRSET=scl;
        return value;
    }
    void send(uint8_t x){
        for(uint8_t n=8;n && ok;--n,x<<=1)bit(x&128);
        if(ok && bit(true))ok=false;
    }
    void begin(uint8_t reg){
        ok=true;
        start();
        send(addr);
        send(reg);
    }
    bool write(uint8_t reg,uint8_t value){
        begin(reg);
        send(value);
        return stop();
    }
    bool read(uint8_t reg,uint8_t *p,uint8_t len){
        begin(reg);
        start();
        send(addr|1);
        for(uint8_t i=0;i<len && ok;i++){
            uint8_t v=0;
            for(uint8_t n=8;n && ok;--n)v=(v<<1)|bit(true);
            p[i]=v;
            if(ok)bit(i==len-1);
        }
        return stop();
    }
    bool configure(){
        uint8_t v[4];
        // A1, TI, 8x averaging, low noise standby, XY, +/-40 mT.
        return read(0x0d,v,3) && (v[0]&3)==1 && v[1]==0x49 && v[2]==0x54 &&
            write(0,0x0c) && write(1,0x10) && write(2,0x30) && write(3,0) &&
            write(0x18,0x10) && read(0,v,4) && v[0]==0x0c && v[1]==0x10 && v[2]==0x30 && v[3]==0;
    }
};

int main(){
    if((FUSE.OSCCFG & FUSE_FREQSEL_gm)!=FREQSEL_20MHZ_gc)return 1;
    _PROTECTED_WRITE(CLKCTRL.MCLKCTRLB,CLKCTRL_PDIV_2X_gc | CLKCTRL_PEN_bm);
    _PROTECTED_WRITE(WDT.CTRLA,WDT_PERIOD_256CLK_gc);
    PORTB.DIRSET=PIN2_bm;
    PORTB.PIN3CTRL=PORT_PULLUPEN_bm;
    USART0.BAUD=(4UL*F_CPU+57600UL)/115200UL;
    USART0.CTRLB=USART_TXEN_bm;
    Bus bus[2]={{PORTA,PIN6_bm,PIN7_bm},{PORTC,PIN1_bm,PIN0_bm}};
    Hub hub[2];
    Counter ctr[4];
    _delay_ms(3);
    uint8_t axle=(VPORTB.IN&PIN3_bm)?'F':'R';
    // Physical order FR, FL, RL, RR. Populate from a complete slow turn.
    const Trim trim[4]={};
    for(uint8_t j=0;j<2;++j){
        bus[j].init();
        ctr[2*j+1].fault=!bus[j].configure();
    }
    PORTA.PIN4CTRL=PORTA.PIN5CTRL=PORT_ISC_BOTHEDGES_gc;
    PORTC.PIN2CTRL=PORTC.PIN3CTRL=PORT_ISC_BOTHEDGES_gc;
    state[0]=(VPORTA.IN>>4)&3;
    state[1]=motor1();
    sei();
    TCA0.SINGLE.PER=6249;
    TCA0.SINGLE.CTRLA=TCA_SINGLE_CLKSEL_DIV16_gc | TCA_SINGLE_ENABLE_bm;
    uint8_t packet[bytes], at=bytes, seq=0, startup=20, prior[2]={};
    for(;;){
        if(TCA0.SINGLE.INTFLAGS & TCA_SINGLE_OVF_bm){
            TCA0.SINGLE.INTFLAGS=TCA_SINGLE_OVF_bm;
            if(at!=bytes)faults[0]=1;
            for(uint8_t j=0;j<2;++j){
                // Trigger once with the register address MSB. Write back
                // the disabled X threshold. Snapshot the associated motor.
                if(!bus[j].write(0x84,0))ctr[2*j+1].fault=true;
                ATOMIC_BLOCK(ATOMIC_RESTORESTATE){
                    ctr[2*j].value=counts[j];
                    ctr[2*j].fault=faults[j];
                }
            }
            _delay_us(950);
            for(uint8_t j=0;j<2;++j){
                Counter &c=ctr[2*j+1];
                uint8_t data[7];
                bool right=physical_channel(2*j,axle)==2;
                if(c.fault || !bus[j].read(0x12,data,7) ||
                   (hub[j].live && ((data[6]>>5)!=((prior[j]+1)&7))) ||
                   !hub[j].decode(c,data,right,trim[(axle=='F'?0:2)+j]))c.fault=true;
                else prior[j]=data[6]>>5;
            }
            if(TCA0.SINGLE.INTFLAGS & TCA_SINGLE_OVF_bm)ctr[0].fault=true;
            encode(packet,ctr,axle,seq++,startup!=0);
            if(startup)--startup;
            at=0;
            wdt_reset();
        }
        if(at<bytes && (USART0.STATUS&USART_DREIF_bm))USART0.TXDATAL=packet[at++];
    }
}
