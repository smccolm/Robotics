#pragma once
#include "verified.h"

// AA01, PCA9685 A5 high. Only LED1_OFF_L varies for the two jaws.
// U18 passes the fixed LED2 window when LED1 is low.
namespace titan { namespace jaw_edge {
constexpr uint8_t address=0x60;
constexpr uint16_t total=614, guard=440, end=verified::jawOn+total;
static_assert(guard < verified::jawOn+window::ticks(1412),"guard before shortest left edge");
static_assert(end-guard<=window::ticks(1630),"limit window with P1 missing");
static_assert(verified::jawOn+window::ticks(1630)<512,"never cross OFF_H page");
inline int encode(uint8_t* buf,int pan,int offset,bool opening,int prior,uint8_t lastPanLow){
    const int state=verified::encode(buf,pan,offset,opening,prior,lastPanLow);
    if(state!=verified::idle)window::channel(buf+8,guard,end);
    return state;
}
}} // namespace titan::jaw_edge
