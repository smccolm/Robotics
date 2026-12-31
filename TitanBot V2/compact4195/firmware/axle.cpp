// ATtiny1616, default factory 20 MHz internal oscillator, prescale by two.
// Poll continuously including during UART output. No blocking serial writes.
#include <avr/io.h>
#include <avr/cpufunc.h>
#include <avr/wdt.h>
#include "frame.h"
using namespace q4195;
int main() {
    if((FUSE.OSCCFG & FUSE_FREQSEL_gm)!=FREQSEL_20MHZ_gc)return 1;
    _PROTECTED_WRITE(CLKCTRL.MCLKCTRLB,CLKCTRL_PDIV_2X_gc | CLKCTRL_PEN_bm);
    _PROTECTED_WRITE(WDT.CTRLA,WDT_PERIOD_256CLK_gc);
    PORTB.DIRSET=PIN2_bm;
    PORTB.PIN3CTRL=PORT_PULLUPEN_bm;
    USART0.BAUD=(4UL*F_CPU+57600UL)/115200UL;
    USART0.CTRLB=USART_TXEN_bm;
    TCA0.SINGLE.PER=6249;
    TCA0.SINGLE.CTRLA=TCA_SINGLE_CLKSEL_DIV16_gc | TCA_SINGLE_ENABLE_bm;
    Counter ctr[4];
    uint8_t packet[bytes], at=bytes, seq=0, startup=20;
    bool init=true;
    for(;;) {
        const uint8_t left=VPORTA.IN,right=VPORTC.IN;
        // PA4..7 = M0A M0B H0A H0B. PC3..0 = M1A M1B H1A H1B.
        const uint8_t phases[]={uint8_t((left>>4)&3),uint8_t(left>>6),
            uint8_t(((right>>3)&1)|((right>>1)&2)),uint8_t(((right>>1)&1)|((right<<1)&2))};
        for(int j=0;j<4;++j){
            if(init)ctr[j].state=phases[j];
            ctr[j].sample(phases[j]);
        }
        init=false;
        if(TCA0.SINGLE.INTFLAGS & TCA_SINGLE_OVF_bm) {
            TCA0.SINGLE.INTFLAGS=TCA_SINGLE_OVF_bm;
            if(at!=bytes)ctr[0].fault=true;
            encode(packet,ctr,(VPORTB.IN&PIN3_bm)?'F':'R',seq++,startup!=0);
            if(startup)--startup;
            at=0;
            wdt_reset();
        }
        if(at<bytes && (USART0.STATUS&USART_DREIF_bm))USART0.TXDATAL=packet[at++];
    }
}
