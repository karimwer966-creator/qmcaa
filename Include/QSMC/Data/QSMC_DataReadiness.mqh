//+------------------------------------------------------------------+
//|                                             QSMC_DataReadiness.mqh |
//|  Gates the pipeline: no readiness, no analysis, no decision.        |
//+------------------------------------------------------------------+
#ifndef QSMC_DATAREADINESS_MQH
#define QSMC_DATAREADINESS_MQH

#include "../Core/QSMC_Types.mqh"
#include "QSMC_MarketSnapshot.mqh"
#include "QSMC_DataValidator.mqh"
#include "QSMC_TimeframeManager.mqh"

enum ENUM_QSMC_READY
{
   QSMC_READY_UNKNOWN   = 0,
   QSMC_READY_READY     = 1,
   QSMC_READY_NOT_READY = 2
};

class CQSMCDataReadiness
{
private:
   int             m_minBars;
   bool            m_initialised;
   ENUM_QSMC_READY m_state;
   string          m_reason;
   datetime        m_checked;
   int             m_execBarsBehind;
   int             m_htfBarsBehind;
   int             m_ltfBarsBehind;
   int             m_gapCounts[QSMC_SNAP_SLOTS];

   // A missing time bucket is observed, not classified as a market closure.
   int CountTimeGaps(const CQSMCMarketSnapshot &snap,const int slot) const
   {
      int seconds=(int)PeriodSeconds(snap.Tf(slot));
      if(seconds<=0)return 0;
      int gaps=0;
      for(int i=1;i<snap.BarCount(slot);i++)
         if((long)snap.BarTime(slot,i-1)-(long)snap.BarTime(slot,i)>(long)seconds)gaps++;
      return gaps;
   }

public:
   CQSMCDataReadiness()
   {
      m_minBars        = 100;
      m_initialised    = false;
      m_state          = QSMC_READY_UNKNOWN;
      m_reason         = "not evaluated";
      m_checked        = 0;
      m_execBarsBehind = 0;
      m_htfBarsBehind  = 0;
      m_ltfBarsBehind  = 0;
      for(int i=0;i<QSMC_SNAP_SLOTS;i++)m_gapCounts[i]=0;
   }

   bool Init(const int minBars)
   {
      if(minBars < 20) return false;
      m_minBars     = minBars;
      m_initialised = true;
      m_state       = QSMC_READY_UNKNOWN;
      m_reason      = "not evaluated";
      m_checked     = 0;
      m_execBarsBehind = 0;
      m_htfBarsBehind  = 0;
      m_ltfBarsBehind  = 0;
      for(int i=0;i<QSMC_SNAP_SLOTS;i++)m_gapCounts[i]=0;
      return true;
   }

   int  MinBars() const { return m_minBars; }
   int GapCount(const int slot) const
   {return (slot>=0 && slot<QSMC_SNAP_SLOTS?m_gapCounts[slot]:0); }
   ENUM_QSMC_READY State() const { return m_state; }
   bool IsReady() const { return (m_state == QSMC_READY_READY); }
   string Reason() const { return m_reason; }
   datetime Checked() const { return m_checked; }

   //+---------------------------------------------------------------+
   //| Evaluate readiness from a snapshot.  Never throws, always sets  |
   //| an explanatory reason (used verbatim in the dashboard/log).     |
   //+---------------------------------------------------------------+
   bool Evaluate(const CQSMCMarketSnapshot &snap, string &why)
   {
      why       = "";
      for(int i=0;i<QSMC_SNAP_SLOTS;i++)m_gapCounts[i]=0;
      m_checked = TimeCurrent();

      if(!m_initialised)
      {
         m_state  = QSMC_READY_NOT_READY;
         m_reason = "readiness module not initialised";
         why      = m_reason;
         return false;
      }

      if(!snap.IsUsable())
      {
         m_state  = QSMC_READY_NOT_READY;
         m_reason = "snapshot unusable (no quote or too few bars)";
         why      = m_reason;
         return false;
      }

      if(snap.BarCount(QSMC_SNAP_EXEC) < m_minBars ||
         snap.BarCount(QSMC_SNAP_HTF)  < 51 ||
         snap.BarCount(QSMC_SNAP_LTF)  < 50)
      {
         m_state  = QSMC_READY_NOT_READY;
         m_reason = StringFormat("insufficient history (%d/%d/%d, need %d/51/50)",
                                 snap.BarCount(QSMC_SNAP_EXEC),
                                 snap.BarCount(QSMC_SNAP_HTF),
                                 snap.BarCount(QSMC_SNAP_LTF), m_minBars);
         why      = m_reason;
         return false;
      }

      string err;
      if(!CQSMCDataValidator::ValidateSnapshot(snap, err))
      {
         m_state  = QSMC_READY_NOT_READY;
         m_reason = err;
         why      = m_reason;
         return false;
      }

      // Report gaps without guessing whether a broker session was closed.
      for(int i=0;i<QSMC_SNAP_SLOTS;i++)m_gapCounts[i]=CountTimeGaps(snap,i);

      //--- staleness: exec may be 3 bars behind at most -----------------
      datetime now = TimeCurrent();
      if(CQSMCDataValidator::IsBarStale(snap.LastBarTime(QSMC_SNAP_EXEC),
                                        snap.Tf(QSMC_SNAP_EXEC), now, 3,
                                        m_execBarsBehind))
      {
         m_state  = QSMC_READY_NOT_READY;
         m_reason = "exec data stale (" + IntegerToString(m_execBarsBehind) + " bars behind)";
         why      = m_reason;
         return false;
      }

      if(CQSMCDataValidator::IsBarStale(snap.LastBarTime(QSMC_SNAP_HTF),
                                        snap.Tf(QSMC_SNAP_HTF), now, 3,
                                        m_htfBarsBehind))
      {
         m_state  = QSMC_READY_NOT_READY;
         m_reason = "htf data stale";
         why      = m_reason;
         return false;
      }

      if(CQSMCDataValidator::IsBarStale(snap.LastBarTime(QSMC_SNAP_LTF),
                                        snap.Tf(QSMC_SNAP_LTF), now, 10,
                                        m_ltfBarsBehind))
      {
         m_state  = QSMC_READY_NOT_READY;
         m_reason = "ltf data stale";
         why      = m_reason;
         return false;
      }

      //--- ATR must be computable: analysis cannot work without it ------
      if(snap.Atr(QSMC_SNAP_EXEC, 14, snap.NewestIndex()) <= 0.0)
      {
         m_state  = QSMC_READY_NOT_READY;
         m_reason = "ATR unavailable (flat or insufficient data)";
         why      = m_reason;
         return false;
      }

      m_state  = QSMC_READY_READY;
      m_reason = "ready";
      if(m_gapCounts[0]>0 || m_gapCounts[1]>0 || m_gapCounts[2]>0)
         m_reason=StringFormat("ready; history time gaps %d/%d/%d (closure status unverified)",
                               m_gapCounts[0],m_gapCounts[1],m_gapCounts[2]);
      why      = m_reason;
      return true;
   }

   string Describe() const
   {
      return StringFormat("readiness=%s reason=%s behind=%d/%d/%d gaps=%d/%d/%d",
                          EnumToString(m_state), m_reason,
                          m_execBarsBehind, m_htfBarsBehind, m_ltfBarsBehind,
                          m_gapCounts[0],m_gapCounts[1],m_gapCounts[2]);
   }
};

#endif // QSMC_DATAREADINESS_MQH
