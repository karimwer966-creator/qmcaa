//+------------------------------------------------------------------+
//|                                               QSMC_ZoneScorer.mqh |
//|  Zone ranking.  Every term is explicit and bounded so the final     |
//|  score is auditable from the dashboard/log.                         |
//|                                                                     |
//|  score = base 0.30                                                  |
//|        + bias alignment            0.20                             |
//|        + displacement quality      0.15                             |
//|        + freshness (age < 20)      0.15                             |
//|        + proximity to price        0.15  (0.20 when inside)          |
//|        + touch count               0.05 / 0.10                      |
//|        - over-touched (> 4)        0.10                             |
//|        - mitigated                 0.40                             |
//+------------------------------------------------------------------+
#ifndef QSMC_ZONESCORER_MQH
#define QSMC_ZONESCORER_MQH

#include "../Core/QSMC_Types.mqh"
#include "../Data/QSMC_MarketSnapshot.mqh"
#include "QSMC_Zones.mqh"

// Contributions are ranking points, not probabilities or independent evidence.
struct SQSMCZoneScoreBreakdown
{
   double base;
   double bias;
   double displacement;
   double freshness;
   double proximity;
   double touches;
   double mitigation;
   double total;
   void Reset()
   {base=0.0;bias=0.0;displacement=0.0;freshness=0.0;proximity=0.0;
    touches=0.0;mitigation=0.0;total=0.0;}
};

class CQSMCZoneScorer
{
public:
   static bool Breakdown(const SQSMCZone &zone,
                         const ENUM_QSMC_BIAS bias,const double price,const double atr,
                         SQSMCZoneScoreBreakdown &out)
   {
      out.Reset();
      if(!MathIsValidNumber(price) || !MathIsValidNumber(atr) ||
         !MathIsValidNumber(zone.top) || !MathIsValidNumber(zone.bottom) ||
         !MathIsValidNumber(zone.displacement) || price<=0.0 || atr<0.0 ||
         zone.top<zone.bottom || zone.bottom<=0.0 || zone.ageBars<0 || zone.touches<0)
         return false;
      out.base=0.30;
      bool demandLike=zone.IsDemandLike();
      if((demandLike && bias==QSMC_BIAS_BULLISH) ||
         (!demandLike && bias==QSMC_BIAS_BEARISH))out.bias=0.20;
      else if(bias!=QSMC_BIAS_NEUTRAL)out.bias=-0.10;
      if(zone.displacement>=1.0)out.displacement=0.15;
      else if(zone.displacement>=0.6)out.displacement=0.08;
      if(zone.ageBars<=20)out.freshness=0.15;
      else if(zone.ageBars<=60)out.freshness=0.07;
      if(atr>QSMC_EPSILON)
      {
         if(zone.Contains(price))out.proximity=0.20;
         else
         {
            double distance=(price<zone.bottom?zone.bottom-price:price-zone.top);
            double atrDistance=distance/atr;
            if(atrDistance<=1.0)out.proximity=0.15;
            else if(atrDistance<=2.5)out.proximity=0.07;
            else out.proximity=-0.05;
         }
      }
      if(zone.touches==1)out.touches=0.05;
      else if(zone.touches==2)out.touches=0.10;
      else if(zone.touches>4)out.touches=-0.10;
      if(zone.mitigated)out.mitigation=-0.40;
      double raw=out.base+out.bias+out.displacement+out.freshness+
                 out.proximity+out.touches+out.mitigation;
      out.total=MathMax(0.0,MathMin(1.0,raw));
      return true;
   }

   static double Score(const SQSMCZone &zone,
                       const CQSMCMarketSnapshot &snap,
                       const ENUM_QSMC_BIAS bias,
                       const double price,
                       const double atr)
   {
      SQSMCZoneScoreBreakdown parts;
      return (Breakdown(zone,bias,price,atr,parts)?parts.total:0.0);
   }

   // Convenience: score in place and return it.
   static double Apply(SQSMCZone &zone,
                       const CQSMCMarketSnapshot &snap,
                       const ENUM_QSMC_BIAS bias,
                       const double price,
                       const double atr)
   {
      zone.score = Score(zone, snap, bias, price, atr);
      return zone.score;
   }
};

#endif // QSMC_ZONESCORER_MQH
