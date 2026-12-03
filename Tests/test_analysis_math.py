#!/usr/bin/env python3
"""Execute actual analytical math headers under host C++ shims, not MetaTrader."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which('g++'), 'host C++ compiler unavailable')
class AnalysisMathTests(unittest.TestCase):
    def test_terminal_selftest_scanner_signature(self):
        # The terminal fixture must supply both structure and zone lookbacks.
        text = (ROOT/'Include/QSMC/Tests/QSMC_Selftest.mqh').read_text()
        self.assertIn('scanners.Scan(fixture,150,150,2,2,', text)

    def test_both_scanner_models_use_zone_confirmation(self):
        text = (ROOT/'Include/QSMC/Analysis/QSMC_Scanners.mqh').read_text()
        self.assertEqual(text.count('CQSMCReaction::ConfirmCurrent('), 2)
        self.assertIn('m_context.ictCandidate=false;', text)
        self.assertIn('m_context.alternateCandidate=false;', text)

    def test_atr_ema_fvg_and_value_area_regressions(self):
        source = r'''
#include "Tests/Harness/host_analysis_shims.hpp"
#include "host_market_snapshot.hpp"
#include "Include/QSMC/Analysis/QSMC_FairValueGaps.mqh"
#include "Include/QSMC/SVP/QSMC_SvpCore.mqh"
#include "Include/QSMC/SVP/QSMC_SvpZones.mqh"
#include "Include/QSMC/SVP/QSMC_SvpLiquidity.mqh"
#include "Include/QSMC/Analysis/QSMC_Sessions.mqh"
#include "Include/QSMC/Analysis/QSMC_Scanners.mqh"

void Bar(MqlRates &r,const datetime time,const double open,const double high,
         const double low,const double close,const long volume=100)
{
   r.time=time;r.open=open;r.high=high;r.low=low;r.close=close;
   r.tick_volume=volume;r.real_volume=0;r.spread=1;
}
CQSMCMarketSnapshot Blank(const int count)
{
   CQSMCMarketSnapshot snap;
   snap.SetSymbol("XAUUSD");snap.SetTimeframes(PERIOD_M15,PERIOD_H4,PERIOD_M5);
   snap.SetClosedOnly(true);snap.SetQuote(100.0,100.1,0.01,10);
   snap.SetContract(2,1.0,0.01,0.01,100.0,0.01,0,0);snap.SetCaptured(g_qsmc_host_now);
   std::vector<MqlRates> rates((size_t)count);
   for(int i=0;i<count;i++)
      Bar(rates[(size_t)i],g_qsmc_host_now-i*900,100.0,100.5,99.5,100.0,100);
   snap.AttachBars(QSMC_SNAP_EXEC,rates,count);
   return snap;
}
void Attach(CQSMCMarketSnapshot &snap,std::vector<MqlRates> &rates)
{snap.AttachBars(QSMC_SNAP_EXEC,rates,(int)rates.size());}

void TestAtr()
{
   // ATR includes the requested bar and the chronologically previous close.
   CQSMCMarketSnapshot atrSnap=Blank(10);
   std::vector<MqlRates> a(10);
   for(int i=0;i<10;i++)Bar(a[(size_t)i],10000-i*900,100.0,100.5,99.5,100.0);
   Bar(a[1],9100,109.5,110.0,109.0,109.5);
   Bar(a[2],8200,100.0,100.5,99.5,100.0);
   Bar(a[3],7300,102.0,110.0,94.0,102.0);
   Bar(a[4],6400,102.0,102.5,101.5,102.0);
   Attach(atrSnap,a);
   const double expectedAtr=(10.0+2.5)/2.0;
   assert(std::abs(atrSnap.Atr(QSMC_SNAP_EXEC,2,1)-expectedAtr)<1e-9);

}
void TestEma()
{
   // EMA is seeded once from the oldest available period, then moves forward.
   CQSMCMarketSnapshot emaSnap=Blank(5);
   std::vector<MqlRates> e(5);
   const double closes[5]={99.0,12.0,11.0,10.0,9.0};
   for(int i=0;i<5;i++)
   {
      double c=closes[i];Bar(e[(size_t)i],10000-i*900,c,c+0.2,c-0.2,c);
   }
   Attach(emaSnap,e);
   assert(std::abs(emaSnap.Ema(QSMC_SNAP_EXEC,3,1)-11.0)<1e-9);

}
void TestFvg()
{
   // Upward displacement: older high < newer low is a bullish FVG.
   CQSMCMarketSnapshot bull=Blank(40);
   std::vector<MqlRates> b(40);
   for(int i=0;i<40;i++)Bar(b[(size_t)i],10000-i*900,100.0,100.25,99.75,100.0);
   Bar(b[4],6400,99.5,100.0,99.0,99.5);
   Bar(b[3],7300,100.5,100.8,100.2,100.6);
   Bar(b[2],8200,101.5,102.0,101.0,101.5);
   Bar(b[1],9100,100.5,100.8,100.4,100.6);
   Attach(bull,b);
   CQSMCFairValueGaps bullGaps;
   assert(bullGaps.Build(bull,QSMC_SNAP_EXEC,10,0.0));
   SQSMCFairValueGap gap;
   assert(bullGaps.BestCurrentRetest(QSMC_FVG_BULLISH,gap));
   assert(gap.formedShift==2 && gap.currentRetest && !gap.filled);
   assert(std::abs(gap.bottom-100.0)<1e-9 && std::abs(gap.top-101.0)<1e-9);
   const double formationAtr=bull.Atr(QSMC_SNAP_EXEC,14,2);
   assert(formationAtr>0.0 && std::abs(gap.sizeAtr-1.0/formationAtr)<1e-9);

   // Mirrored downward geometry is bearish and fills from above.
   CQSMCMarketSnapshot bear=Blank(40);
   std::vector<MqlRates> d(40);
   for(int i=0;i<40;i++)Bar(d[(size_t)i],10000-i*900,100.0,100.25,99.75,100.0);
   Bar(d[4],6400,101.5,102.0,101.0,101.5);
   Bar(d[3],7300,100.5,100.8,100.2,100.4);
   Bar(d[2],8200,99.5,100.0,99.0,99.5);
   Bar(d[1],9100,100.5,100.6,100.4,100.5);
   Attach(bear,d);
   CQSMCFairValueGaps bearGaps;
   assert(bearGaps.Build(bear,QSMC_SNAP_EXEC,10,0.0));
   assert(bearGaps.BestCurrentRetest(QSMC_FVG_BEARISH,gap));
   assert(gap.formedShift==2 && !gap.filled);

}
void TestValueArea()
{
   // Uniform ten-bin profile with an edge POC must reach 70%, not stop at 20%.
   CQSMCMarketSnapshot profileSnap=Blank(22);
   std::vector<MqlRates> p(22);
   for(int i=0;i<22;i++)Bar(p[(size_t)i],10000-i*900,100.0,100.0,100.0,100.0,100);
   for(int i=1;i<=20;i++)
   {
      double price=91.0+(double)((i-1)%10);
      Bar(p[(size_t)i],10000-i*900,price,price,price,price,100);
   }
   Attach(profileSnap,p);
   CQSMCSvpCore profile;
   assert(profile.Build(profileSnap,QSMC_SNAP_EXEC,20,10,70.0));
   assert(profile.TickVolumeBased());
   double included=0.0;bool seenEnd=false;
   for(int i=0;i<profile.BinCount();i++)
   {
      SQSMCProfileBin bin;assert(profile.GetBin(i,bin));
      if(bin.inValueArea){assert(!seenEnd);included+=bin.volume;}
      else seenEnd=true;
   }
   assert(included+1e-8>=profile.TotalVolume()*0.70);
   assert(included<profile.TotalVolume()*0.90);
   assert(std::abs(profile.Val()-profile.ProfileLow())<1e-9);
   for(auto &bar:p)bar.tick_volume=0;
   Attach(profileSnap,p);
   assert(profile.Build(profileSnap,QSMC_SNAP_EXEC,20,10,70.0));
   assert(profile.IsReady() && !profile.TickVolumeBased());

}
void TestWrappingSession()
{
   // Wrapping 22:00-04:00 session evaluated at 01:00: active bars are not
   // completed previous-day liquidity; the Dec30/31 range remains previous.
   CQSMCMarketSnapshot sessionSnap=Blank(400);
   std::vector<MqlRates> s(400);
   MqlDateTime day{};day.year=2024;day.mon=1;day.day=2;day.hour=1;
   datetime evaluated=StructToTime(day);
   for(int i=0;i<400;i++)
      Bar(s[(size_t)i],evaluated+(1-i)*300,100.0,100.5,99.5,100.0,100);
   Bar(s[0],evaluated+300,100.0,110.0,90.0,100.0,100); // raw/forming bar
   Bar(s[1],evaluated,100.0,110.0,90.0,100.0,100);     // active evaluated bar
   Bar(s[2],evaluated-300,100.0,108.0,92.0,100.0,100); // active, must be excluded
   for(int i=3;i<400;i++)
   {
      datetime t=s[(size_t)i].time;
      MqlDateTime dt{};TimeToStruct(t,dt);
      int minute=dt.hour*60+dt.min;
      // Dec30 22:00 through Dec31 03:55: intended previous completed range.
      datetime anchor=evaluated-25*3600; // Dec31 00:00
      if(t>=anchor-2*3600 && t<anchor+4*3600)
         Bar(s[(size_t)i],t,100.0,120.0,80.0,100.0,100);
      else if(minute>=1320 || minute<240)
         Bar(s[(size_t)i],t,100.0,108.0,92.0,100.0,100);
   }
   Attach(sessionSnap,s);
   SQSMCSessionContext session;
   assert(CQSMCSessions::Evaluate(sessionSnap,QSMC_SNAP_EXEC,true,
                                  1320,240,0,0,0,0,session));
   const SQSMCSessionRange &asia=session.ranges[QSMC_SESSION_ASIA];
   assert(asia.activeNow && !asia.currentReady && asia.previousReady);
   assert(std::abs(asia.previousHigh-120.0)<1e-9);
   assert(std::abs(asia.previousLow-80.0)<1e-9);
}
void TestIctChronology()
{
   for(int direction=QSMC_DIR_BUY;direction<=QSMC_DIR_SELL;direction++)
   {
      const bool buy=(direction==QSMC_DIR_BUY);
      CQSMCMarketSnapshot snap=Blank(60);
      std::vector<MqlRates> r(60);
      for(int i=0;i<60;i++)
         Bar(r[(size_t)i],g_qsmc_host_now-i*900,100.0,100.8,99.2,100.0,100);
      // Series timeline: current retest=1, FVG=2, MSS=3, raid=4,
      // and a pre-raid opposing pivot=6 confirmed by bar 4.
      auto set=[&](int i,double o,double h,double l,double c)
      {Bar(r[(size_t)i],g_qsmc_host_now-i*900,o,h,l,c,100);};
      if(buy)
      {
         set(6,100.0,105.0,98.0,102.0);set(5,100.0,102.0,98.5,100.0);
         set(7,100.0,103.0,98.5,100.0);set(8,100.0,102.0,98.5,100.0);
         set(4,99.0,100.0,90.0,99.0);       // completed-low raid
         set(3,100.0,111.0,99.0,110.0);     // bullish MSS through 105
         set(2,110.0,112.0,101.0,111.0);    // bullish FVG [100,101]
         set(1,102.0,102.0,100.5,101.5);    // current unfilled retest
      }
      else
      {
         set(6,100.0,102.0,95.0,98.0);set(5,100.0,101.5,98.0,100.0);
         set(7,100.0,101.5,97.0,100.0);set(8,100.0,101.5,98.0,100.0);
         set(4,101.0,110.0,100.0,101.0);    // completed-high raid
         set(3,100.0,101.0,89.0,90.0);      // bearish MSS through 95
         set(2,90.0,99.0,88.0,89.0);        // bearish FVG [99,100]
         set(1,98.0,99.5,98.0,98.5);        // current unfilled retest
      }
      Attach(snap,r);
      CQSMCStructure structure;assert(structure.Detect(snap,QSMC_SNAP_EXEC,30,2,2));
      CQSMCFairValueGaps gaps;assert(gaps.Build(snap,QSMC_SNAP_EXEC,30,0.0));
      SQSMCSessionContext sessions;sessions.Reset();sessions.ready=true;
      sessions.inLondonOrNewYork=true;sessions.activeSession="LONDON";
      sessions.sweptLow=buy;sessions.sweptHigh=!buy;
      sessions.sweptLowShift=buy?4:-1;sessions.sweptHighShift=buy?-1:4;
      sessions.sweptLowLevel=95.0;sessions.sweptHighLevel=105.0;
      SQSMCICTSetup setup;
      assert(CQSMCICTSetupModel::Evaluate(snap,QSMC_SNAP_EXEC,structure,sessions,gaps,
                                          2,1.0,setup));
      assert(setup.ready && setup.candidate && setup.stage==QSMC_ICT_WATCH_CANDIDATE);
      assert(setup.direction==direction && setup.mssTime==snap.BarTime(QSMC_SNAP_EXEC,3));
   }
}
void TestZoneMerge()
{
   CQSMCMarketSnapshot snap=Blank(60);std::vector<MqlRates> r(60);
   for(int i=0;i<60;i++)Bar(r[(size_t)i],g_qsmc_host_now-i*900,100.0,100.8,99.2,100.0,100);
   auto set=[&](int i,double o,double h,double l,double c)
   {Bar(r[(size_t)i],g_qsmc_host_now-i*900,o,h,l,c,100);};
   // Newer supply at shift 6 is unmitigated; the older overlapping supply
   // at shift 12 is mitigated by the newer pivot's close above its top.
   set(6,105.5,106.0,105.0,106.0);set(5,105.8,105.9,103.7,103.8);
   set(12,105.5,105.95,105.0,105.5);set(11,105.8,105.9,103.7,103.8);
   Attach(snap,r);
   CQSMCStructure structure;assert(structure.Detect(snap,QSMC_SNAP_EXEC,30,2,2));
   CQSMCZones zones;assert(zones.Build(snap,structure,QSMC_SNAP_EXEC,30,0.10,0.5));
   bool foundNewer=false;
   for(int i=0;i<zones.Count();i++)
   {
      SQSMCZone zone;assert(zones.Get(i,zone));
      if(zone.type==QSMC_ZONE_SUPPLY && std::abs(zone.top-106.0)<1e-9)
      {foundNewer=true;assert(zone.createdShift==6 && !zone.mitigated);}
      assert(!(zone.type==QSMC_ZONE_SUPPLY && std::abs(zone.top-105.95)<1e-9));
   }
   assert(foundNewer);
}
void TestSvpUnknownInteractions()
{
   CQSMCMarketSnapshot snap=Blank(30);std::vector<MqlRates> bars(30);
   for(int i=0;i<30;i++)Bar(bars[(size_t)i],g_qsmc_host_now-i*900,100.0,100.0,100.0,100.0,100);
   Bar(bars[19],g_qsmc_host_now-19*900,90.0,90.0,90.0,90.0,100);
   Bar(bars[20],g_qsmc_host_now-20*900,110.0,110.0,110.0,110.0,100);
   Attach(snap,bars);CQSMCSvpCore profile;
   assert(profile.Build(snap,QSMC_SNAP_EXEC,20,10,70.0));
   CQSMCSvpZones zones;assert(zones.Build(profile,100.0,1.0));
   for(int i=0;i<zones.Count();i++)
   {SQSMCZone z;assert(zones.Get(i,z));assert(!z.interactionKnown && z.touches==-1);}
   CQSMCSvpLiquidity levels;assert(levels.Build(profile,100.0));
   for(int i=0;i<levels.Count();i++)
   {SQSMCLevel level;assert(levels.Get(i,level));assert(!level.interactionKnown && level.touches==-1);}
}
void TestLiquidityChronology()
{
   CQSMCMarketSnapshot snap=Blank(40);std::vector<MqlRates> bars(40);
   for(int i=0;i<40;i++)Bar(bars[(size_t)i],g_qsmc_host_now-i*900,100.0,100.5,99.5,100.0);
   // The newer pivot is 104; its sweep is shift 3. The older 106 pivot
   // is swept more recently at shift 2, whose close is above 104.
   Bar(bars[12],g_qsmc_host_now-12*900,100.0,106.0,99.0,100.0);
   Bar(bars[8],g_qsmc_host_now-8*900,100.0,104.0,99.0,100.0);
   Bar(bars[3],g_qsmc_host_now-3*900,100.0,105.0,99.0,100.0);
   Bar(bars[2],g_qsmc_host_now-2*900,105.0,107.0,103.0,105.5);
   Attach(snap,bars);
   CQSMCStructure structure;assert(structure.Detect(snap,QSMC_SNAP_EXEC,30,2,2));
   CQSMCLiquidityValue levels;assert(levels.Detect(snap,structure,QSMC_SNAP_EXEC,30,0.01));
   bool first=false,second=false;
   for(int i=0;i<levels.Count();i++)
   {
      SQSMCLevel level;assert(levels.Get(i,level));
      if(level.swept)assert(level.available>0 && level.sweepTime>level.available);
      if(level.IsUpper() && std::abs(level.price-104.0)<1e-9)
         {assert(level.swept && level.sweepTime==bars[3].time);first=true;}
      if(level.IsUpper() && std::abs(level.price-106.0)<1e-9)
         {assert(level.swept && level.sweepTime==bars[2].time);second=true;}
   }
   assert(first && second);
   SQSMCLevel recent;assert(levels.RecentSweep(true,recent));
   assert(std::abs(recent.price-106.0)<1e-9 && recent.sweepTime==bars[2].time);

   // Even with a broad tolerance, upper and lower references stay distinct.
   assert(levels.Detect(snap,structure,QSMC_SNAP_EXEC,30,10.0));
   bool upper=false,lower=false;
   for(int i=0;i<levels.Count();i++)
   {SQSMCLevel level;assert(levels.Get(i,level));upper|=level.IsUpper();lower|=level.IsLower();
    if(level.swept)assert(level.sweepTime>level.available);}
   assert(upper && lower);

   // A pivot that contributes to the equal-high level is not its own sweep:
   // it occurred before the second pivot was confirmed.
   for(int i=0;i<40;i++)Bar(bars[(size_t)i],g_qsmc_host_now-i*900,100.0,100.5,99.5,100.0);
   Bar(bars[10],g_qsmc_host_now-10*900,105.5,105.95,105.0,105.5);
   Bar(bars[4],g_qsmc_host_now-4*900,105.5,106.0,105.0,105.5);
   Attach(snap,bars);assert(structure.Detect(snap,QSMC_SNAP_EXEC,30,2,2));
   assert(levels.Detect(snap,structure,QSMC_SNAP_EXEC,30,0.10));
   bool equalFound=false;
   for(int i=0;i<levels.Count();i++)
   {SQSMCLevel level;assert(levels.Get(i,level));
    if(level.type==QSMC_LEVEL_EQUAL_HIGH){assert(!level.swept);equalFound=true;}}
   assert(equalFound);
   Bar(bars[1],g_qsmc_host_now-900,105.5,106.2,105.0,105.5);
   Attach(snap,bars);assert(structure.Detect(snap,QSMC_SNAP_EXEC,30,2,2));
   assert(levels.Detect(snap,structure,QSMC_SNAP_EXEC,30,0.10));
   equalFound=false;
   for(int i=0;i<levels.Count();i++)
   {SQSMCLevel level;assert(levels.Get(i,level));
    if(level.type==QSMC_LEVEL_EQUAL_HIGH){assert(level.swept && level.sweepTime==bars[1].time);equalFound=true;}}
   assert(equalFound);
}
void TestZoneBreakdown()
{
   CQSMCMarketSnapshot snap=Blank(20);SQSMCZone z;z.Reset();
   z.type=QSMC_ZONE_DEMAND;z.bottom=100.0;z.top=101.0;z.ageBars=10;
   z.displacement=1.2;z.touches=2;
   SQSMCZoneScoreBreakdown b;
   assert(CQSMCZoneScorer::Breakdown(z,QSMC_BIAS_BULLISH,100.5,1.0,b));
   assert(b.total>=0.0 && b.total<=1.0);
   assert(std::abs(b.total-std::min(1.0,std::max(0.0,b.base+b.bias+b.displacement+b.freshness+b.proximity+b.touches+b.mitigation)))<1e-9);
   assert(b.total==CQSMCZoneScorer::Score(z,snap,QSMC_BIAS_BULLISH,100.5,1.0));
   z.displacement=std::numeric_limits<double>::quiet_NaN();
   assert(!CQSMCZoneScorer::Breakdown(z,QSMC_BIAS_BULLISH,100.5,1.0,b));
   SQSMCScanContext context;context.Reset();
   assert(context.zoneEdge.find("NO_EDGE")!=string::npos);
}
void TestZoneDistance()
{
   CQSMCMarketSnapshot snap=Blank(20);SQSMCZone z;z.Reset();
   z.type=QSMC_ZONE_DEMAND;z.bottom=100.0;z.top=101.0;z.ageBars=100;
   double near=CQSMCZoneScorer::Score(z,snap,QSMC_BIAS_NEUTRAL,99.5,1.0);
   double far=CQSMCZoneScorer::Score(z,snap,QSMC_BIAS_NEUTRAL,90.0,1.0);
   assert(near>far);
   z.type=QSMC_ZONE_SUPPLY;
   near=CQSMCZoneScorer::Score(z,snap,QSMC_BIAS_NEUTRAL,101.5,1.0);
   far=CQSMCZoneScorer::Score(z,snap,QSMC_BIAS_NEUTRAL,110.0,1.0);
   assert(near>far);
}
void TestProxyQuality()
{
   CQSMCMarketSnapshot snap=Blank(20);std::vector<MqlRates> bars(20);
   for(int i=0;i<20;i++)Bar(bars[(size_t)i],g_qsmc_host_now-i*900,100.0,101.0,99.0,100.0,0);
   Attach(snap,bars);SQSMCOrderFlowProxyResult flow;
   assert(!CQSMCOrderFlowProxy::Calculate(snap,QSMC_SNAP_EXEC,10,flow));
   assert(!flow.ready && flow.quality=="unavailable");
   bars[1].tick_volume=100;Attach(snap,bars);
   assert(!CQSMCOrderFlowProxy::Calculate(snap,QSMC_SNAP_EXEC,10,flow));
   assert(flow.barsWithVolume==1 && std::abs(flow.volumeCoverage-0.1)<1e-9);
   for(int i=1;i<=10;i++)bars[(size_t)i].tick_volume=100;
   Attach(snap,bars);
   assert(CQSMCOrderFlowProxy::Calculate(snap,QSMC_SNAP_EXEC,10,flow));
   assert(flow.ready && flow.quality.find("proxy")!=string::npos && flow.pressure==0.0);
   assert(flow.barsWithVolume==10 && flow.volumeCoverage==1.0);
   assert(std::abs(flow.estimatedBuyShare+flow.estimatedSellShare-1.0)<1e-9);
}
void TestZoneCausality()
{
   CQSMCMarketSnapshot snap=Blank(60);std::vector<MqlRates> bars(60);
   for(int i=0;i<60;i++)Bar(bars[(size_t)i],g_qsmc_host_now-i*900,100.0,100.8,99.2,100.0);
   Bar(bars[6],g_qsmc_host_now-6*900,105.5,106.0,105.0,105.7);
   Bar(bars[5],g_qsmc_host_now-5*900,105.8,105.9,103.7,103.8);
   Attach(snap,bars);
   CQSMCStructure st;assert(st.Detect(snap,QSMC_SNAP_EXEC,30,2,2));
   CQSMCZones zones;assert(zones.Build(snap,st,QSMC_SNAP_EXEC,30,0.10,snap.Atr(QSMC_SNAP_EXEC,14,1)));
   SQSMCZone before;bool found=false;
   for(int i=0;i<zones.Count();i++)
   {SQSMCZone z;assert(zones.Get(i,z));if(z.type==QSMC_ZONE_SUPPLY && z.createdShift==6){before=z;found=true;break;}}
   assert(found && before.availableShift==4 && before.available==bars[4].time);
   assert(before.touches==0); // bars 5 and 4 cannot be post-availability touches
   // Later volatility cannot change already formed zone geometry.
   Bar(bars[1],g_qsmc_host_now-900,100.0,130.0,80.0,100.0);
   Attach(snap,bars);
   assert(st.Detect(snap,QSMC_SNAP_EXEC,30,2,2));
   assert(zones.Build(snap,st,QSMC_SNAP_EXEC,30,0.10,snap.Atr(QSMC_SNAP_EXEC,14,1)));
   found=false;
   for(int i=0;i<zones.Count();i++)
   {SQSMCZone z;assert(zones.Get(i,z));if(z.type==QSMC_ZONE_SUPPLY && z.createdShift==6)
      {assert(std::abs(z.bottom-before.bottom)<1e-9 && z.top==before.top);found=true;break;}}
   assert(found);
}
void TestZoneConfirmation()
{
   CQSMCMarketSnapshot snap=Blank(40);std::vector<MqlRates> bars(40);
   for(int i=0;i<40;i++)Bar(bars[(size_t)i],g_qsmc_host_now-i*900,100.0,100.5,99.5,100.0);
   const datetime formed=bars[2].time;string why;
   // An ordinary bullish touch with a close above mid is not a rejection pattern.
   Bar(bars[1],g_qsmc_host_now-900,100.0,100.8,99.8,100.7);
   Attach(snap,bars);
   assert(!CQSMCReaction::ConfirmCurrent(snap,QSMC_SNAP_EXEC,99.5,100.5,QSMC_DIR_BUY,formed,why));
   Bar(bars[1],g_qsmc_host_now-900,100.3,100.5,99.5,100.4);
   Attach(snap,bars);
   assert(CQSMCReaction::ConfirmCurrent(snap,QSMC_SNAP_EXEC,99.5,100.5,QSMC_DIR_BUY,formed,why));
   assert(!CQSMCReaction::ConfirmCurrent(snap,QSMC_SNAP_EXEC,99.5,100.5,QSMC_DIR_SELL,formed,why));
   assert(!CQSMCReaction::ConfirmCurrent(snap,QSMC_SNAP_EXEC,99.5,100.5,QSMC_DIR_BUY,bars[1].time,why));
   // Mirrored rejection and no-touch cases.
   Bar(bars[1],g_qsmc_host_now-900,99.7,100.5,99.5,99.6);
   Attach(snap,bars);
   assert(CQSMCReaction::ConfirmCurrent(snap,QSMC_SNAP_EXEC,99.5,100.5,QSMC_DIR_SELL,formed,why));
   Bar(bars[1],g_qsmc_host_now-900,102.0,103.0,101.0,102.0);
   Attach(snap,bars);
   assert(!CQSMCReaction::ConfirmCurrent(snap,QSMC_SNAP_EXEC,99.5,100.5,QSMC_DIR_SELL,formed,why));
   snap.SetClosedOnly(false);
   assert(!CQSMCReaction::ConfirmCurrent(snap,QSMC_SNAP_EXEC,99.5,100.5,QSMC_DIR_BUY,formed,why));
}
void TestClosedHtfBias()
{
   CQSMCMarketSnapshot snap=Blank(80);
   std::vector<MqlRates> bars(80);
   for(int i=0;i<80;i++)
   {
      double c=100.0+0.01*(80-i);
      Bar(bars[(size_t)i],g_qsmc_host_now-i*900,c,c+0.5,c-0.5,c);
   }
   for(int slot=0;slot<QSMC_SNAP_SLOTS;slot++)snap.AttachBars(slot,bars,80);
   snap.SetClosedOnly(false);
   CQSMCStructure structure;
   SQSMCBiasResult first,second;
   assert(CQSMCBias::Compute(snap,structure,first));
   Bar(bars[0],g_qsmc_host_now,200.0,201.0,199.0,200.0);
   snap.AttachBars(QSMC_SNAP_HTF,bars,80);
   assert(CQSMCBias::Compute(snap,structure,second));
   assert(first.htfClose==second.htfClose && first.htfEma==second.htfEma);
   assert(first.score==second.score);
}
void TestZoneLookback()
{
   CQSMCMarketSnapshot snap=Blank(180);
   std::vector<MqlRates> z(180);
   for(int i=0;i<180;i++)
   {
      int chronological=179-i,phase=chronological%20;
      double distance=phase<=10?phase:20-phase;
      double price=100.0+0.002*chronological+distance;
      Bar(z[(size_t)i],g_qsmc_host_now-i*900,price-0.4,price+0.6,price-0.6,price+0.4,100);
   }
   for(int slot=0;slot<QSMC_SNAP_SLOTS;slot++)snap.AttachBars(slot,z,(int)z.size());
   CQSMCScanners scanners;string why;
   assert(scanners.Scan(snap,120,60,2,2,0.10,why));
   assert(scanners.ZoneLookback()==60);
}

int main(int argc,char **argv)
{
   assert(argc==2);
   const string test=argv[1];
   if(test=="atr")TestAtr();
   else if(test=="ema")TestEma();
   else if(test=="fvg")TestFvg();
   else if(test=="value_area")TestValueArea();
   else if(test=="wrapping_session")TestWrappingSession();
   else if(test=="zone_lookback")TestZoneLookback();
   else if(test=="closed_htf_bias")TestClosedHtfBias();
   else if(test=="zone_confirmation")TestZoneConfirmation();
   else if(test=="zone_causality")TestZoneCausality();
   else if(test=="proxy_quality")TestProxyQuality();
   else if(test=="zone_distance")TestZoneDistance();
   else if(test=="zone_breakdown")TestZoneBreakdown();
   else if(test=="liquidity_chronology")TestLiquidityChronology();
   else if(test=="svp_unknown")TestSvpUnknownInteractions();
   else if(test=="ict_chronology")TestIctChronology();
   else if(test=="zone_merge")TestZoneMerge();
   else return 2;
   return 0;
}
'''
        with tempfile.TemporaryDirectory(prefix='qsmc-analysis-math-') as tmp:
            # C++ has no MQL unsized member-array syntax. Adapt only those
            # declarations/parameters to std::vector; algorithm text is unchanged.
            snapshot = (ROOT/'Include/QSMC/Data/QSMC_MarketSnapshot.mqh').read_text()
            snapshot = snapshot.replace('MqlRates         m_exec[];', 'std::vector<MqlRates> m_exec;')
            snapshot = snapshot.replace('MqlRates         m_htf[];', 'std::vector<MqlRates> m_htf;')
            snapshot = snapshot.replace('MqlRates         m_ltf[];', 'std::vector<MqlRates> m_ltf;')
            snapshot = snapshot.replace('const MqlRates &rates[]', 'const std::vector<MqlRates> &rates')
            snapshot = snapshot.replace('"../Core/', '"Include/QSMC/Core/')
            (Path(tmp)/'host_market_snapshot.hpp').write_text(snapshot)
            cpp, binary = Path(tmp)/'analysis_math.cpp', Path(tmp)/'analysis_math'
            cpp.write_text(source)
            subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror',
                            '-Wno-unused-parameter','-I',tmp,'-I',str(ROOT),str(cpp),'-o',str(binary)],check=True)
            for case in ('atr','ema','fvg','value_area','wrapping_session','zone_lookback','ict_chronology','zone_merge','closed_htf_bias','zone_confirmation','zone_causality','proxy_quality','zone_distance','zone_breakdown','liquidity_chronology','svp_unknown'):
                with self.subTest(case=case):
                    subprocess.run([str(binary),case],check=True)


if __name__ == '__main__':
    unittest.main()
