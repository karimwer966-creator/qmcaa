#!/usr/bin/env python3
"""Host fault-injection tests for snapshot and market-data safety boundaries."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which('g++'), 'host C++ compiler unavailable')
class DataIntegrityTests(unittest.TestCase):
    def test_snapshot_readiness_and_fake_terminal_regressions(self):
        source = r'''
#include "Tests/Harness/host_analysis_shims.hpp"
#include "host_data_provider.hpp"
#include "host_data_validator.hpp"
#include "host_data_readiness.hpp"
#include "host_market_data.hpp"

void AttachFlat(CQSMCMarketSnapshot &snap,const int slot,const int count,const int seconds=900)
{
   std::vector<MqlRates> rates((size_t)count);
   for(int i=0;i<count;i++)
   {
      MqlRates &r=rates[(size_t)i];r.time=g_qsmc_host_now-i*seconds;
      r.open=100.0;r.high=100.5;r.low=99.5;r.close=100.0;r.tick_volume=100;
   }
   assert(snap.AttachBars(slot,rates,count));
}
CQSMCMarketSnapshot MakeSnapshot(const int exec=100,const int htf=51,const int ltf=50)
{
   CQSMCMarketSnapshot snap;snap.SetSymbol("XAUUSD");
   snap.SetTimeframes(PERIOD_M15,PERIOD_H4,PERIOD_M5);snap.SetClosedOnly(true);
   snap.SetQuote(100.0,100.25,0.01,25);
   snap.SetContract(2,1.0,0.01,0.01,100.0,0.01,0,0);snap.SetCaptured(g_qsmc_host_now);
   AttachFlat(snap,QSMC_SNAP_EXEC,exec);AttachFlat(snap,QSMC_SNAP_HTF,htf);
   AttachFlat(snap,QSMC_SNAP_LTF,ltf);return snap;
}
void TestSnapshotLifecycle()
{
   CQSMCMarketSnapshot snap=MakeSnapshot(20,20,20);
   std::vector<MqlRates> empty;
   assert(snap.AttachBars(QSMC_SNAP_EXEC,empty,0));
   assert(snap.BarCount(QSMC_SNAP_EXEC)==0 && snap.LastBarTime(QSMC_SNAP_EXEC)==0);
   AttachFlat(snap,QSMC_SNAP_EXEC,20);
   g_qsmc_fail_array_resize=true;
   std::vector<MqlRates> twenty((size_t)20);
   assert(!snap.AttachBars(QSMC_SNAP_EXEC,twenty,20));
   assert(snap.BarCount(QSMC_SNAP_EXEC)==0 && snap.LastBarTime(QSMC_SNAP_EXEC)==0);
   g_qsmc_fail_array_resize=false;
   assert(!snap.AttachBars(QSMC_SNAP_EXEC,twenty,21));
   AttachFlat(snap,QSMC_SNAP_EXEC,20);
   snap.Reset();
   assert(!snap.IsUsable() && snap.Point()==0.0 && snap.TickValue()==0.0);
   assert(snap.Symbol().empty() && snap.Captured()==0);
   for(int slot=0;slot<QSMC_SNAP_SLOTS;slot++)
      assert(snap.BarCount(slot)==0 && snap.LastBarTime(slot)==0 && snap.Tf(slot)==PERIOD_CURRENT);
}
void TestValidationAndReadiness()
{
   CQSMCMarketSnapshot allocationTest=MakeSnapshot();
   string allocationError;
   g_qsmc_fail_array_resize=true;
   assert(!CQSMCDataValidator::ValidateSnapshot(allocationTest,allocationError));
   assert(allocationError.find("allocation failed")!=string::npos);
   g_qsmc_fail_array_resize=false;
   CQSMCMarketSnapshot invalid=MakeSnapshot();
   MqlRates bar;assert(invalid.Bar(QSMC_SNAP_EXEC,2,bar));
   bar.high=std::numeric_limits<double>::quiet_NaN();
   std::vector<MqlRates> copy;copy.resize(100);
   for(int i=0;i<100;i++)assert(invalid.Bar(QSMC_SNAP_EXEC,i,copy[(size_t)i]));
   copy[2]=bar;
   assert(invalid.AttachBars(QSMC_SNAP_EXEC,copy,100));
   string error;assert(!CQSMCDataValidator::ValidateSnapshot(invalid,error));
   int behind=-1;
   assert(CQSMCDataValidator::IsBarStale(g_qsmc_host_now+60,PERIOD_M15,g_qsmc_host_now,3,behind));

   CQSMCMarketSnapshot shortHtf=MakeSnapshot(100,50,50);
   CQSMCDataReadiness readiness;assert(readiness.Init(20));string why;
   assert(!readiness.Evaluate(shortHtf,why));
   assert(readiness.Checked()==g_qsmc_host_now);
   AttachFlat(shortHtf,QSMC_SNAP_HTF,51);
   assert(readiness.Evaluate(shortHtf,why));
   assert(readiness.GapCount(QSMC_SNAP_EXEC)==0);
   // Shift the older tail by one period: monotonic data can still have a gap.
   std::vector<MqlRates> gapped(100);
   for(int i=0;i<100;i++)
   {assert(shortHtf.Bar(QSMC_SNAP_EXEC,i,gapped[(size_t)i]));
    if(i>=2)gapped[(size_t)i].time-=900;}
   assert(shortHtf.AttachBars(QSMC_SNAP_EXEC,gapped,100));
   assert(readiness.Evaluate(shortHtf,why));
   assert(readiness.GapCount(QSMC_SNAP_EXEC)==1);
   assert(readiness.Init(20));
   assert(readiness.GapCount(QSMC_SNAP_EXEC)==0);
   assert(readiness.State()==QSMC_READY_UNKNOWN && readiness.Checked()==0);
   assert(readiness.Reason()=="not evaluated");
}
void TestProviderAndMarketData()
{
   g_qsmc_host_tick.time=g_qsmc_host_now;g_qsmc_host_tick.time_msc=g_qsmc_host_now*1000;
   g_qsmc_host_tick.bid=100.0;g_qsmc_host_tick.ask=100.25;
   g_qsmc_host_stream_bid=100.0;g_qsmc_host_stream_ask=100.75;
   g_qsmc_host_series_synchronized=true;
   CQSMCDataProvider provider;assert(provider.Init("XAUUSD"));
   CQSMCMarketData data;
   assert(data.Init(&provider,"XAUUSD",PERIOD_M15,PERIOD_H4,PERIOD_M5,120,true));
   SQSMCResult result;assert(data.Refresh(result));
   CQSMCMarketSnapshot snap;assert(data.CopySnapshot(snap));
   assert(snap.SpreadPoints()==25 && snap.Captured()==g_qsmc_host_now);

   // Reinitialization must invalidate the prior usable snapshot.
   assert(data.Init(&provider,"XAUUSD",PERIOD_M15,PERIOD_H4,PERIOD_M5,120,true));
   assert(!data.HasData() && data.Refreshes()==0);

   // A synchronized but partial copy must not reach analysis.
   g_qsmc_host_copy_limit=110;
   assert(!data.Refresh(result) && !data.HasData());
   assert(provider.LastCopied()==110);
   g_qsmc_host_copy_limit=-1;
   assert(data.Refresh(result) && data.HasData());

   // A quote for this symbol can be stale while the server clock advances.
   g_qsmc_host_tick.time=g_qsmc_host_now-31;
   g_qsmc_host_tick.time_msc=g_qsmc_host_tick.time*1000;
   assert(!data.Refresh(result) && !data.HasData());

   // Future terminal tick timestamps and unsynchronized history fail closed.
   g_qsmc_host_tick.time=g_qsmc_host_now+60;
   g_qsmc_host_tick.time_msc=g_qsmc_host_tick.time*1000;
   assert(!data.Refresh(result) && !data.HasData());
   g_qsmc_host_tick.time=g_qsmc_host_now;g_qsmc_host_tick.time_msc=g_qsmc_host_now*1000;
   g_qsmc_host_series_synchronized=false;
   assert(!data.Refresh(result) && !data.HasData());
}
int main(int argc,char **argv)
{
   assert(argc==2);const string test=argv[1];
   if(test=="snapshot_lifecycle")TestSnapshotLifecycle();
   else if(test=="validation_readiness")TestValidationAndReadiness();
   else if(test=="provider_market_data")TestProviderAndMarketData();
   else return 2;
   return 0;
}
'''
        with tempfile.TemporaryDirectory(prefix='qsmc-data-integrity-') as tmp:
            tmp_path = Path(tmp)

            def adapt(relative, output, replacements):
                text = (ROOT/relative).read_text()
                for old, new in replacements:
                    text = text.replace(old, new)
                (tmp_path/output).write_text(text)

            adapt('Include/QSMC/Data/QSMC_MarketSnapshot.mqh', 'host_market_snapshot.hpp', [
                ('MqlRates         m_exec[];', 'std::vector<MqlRates> m_exec;'),
                ('MqlRates         m_htf[];', 'std::vector<MqlRates> m_htf;'),
                ('MqlRates         m_ltf[];', 'std::vector<MqlRates> m_ltf;'),
                ('const MqlRates &rates[]', 'const std::vector<MqlRates> &rates'),
                ('"../Core/', '"Include/QSMC/Core/'),
            ])
            adapt('Include/QSMC/Data/QSMC_DataProvider.mqh', 'host_data_provider.hpp', [
                ('MqlRates &rates[]', 'std::vector<MqlRates> &rates'),
                ('"../Core/', '"Include/QSMC/Core/'),
            ])
            adapt('Include/QSMC/Data/QSMC_DataValidator.mqh', 'host_data_validator.hpp', [
                ('const MqlRates &rates[]', 'const std::vector<MqlRates> &rates'),
                ('MqlRates tmp[];', 'std::vector<MqlRates> tmp;'),
                ('"../Core/', '"Include/QSMC/Core/'),
                ('"QSMC_MarketSnapshot.mqh"', '"host_market_snapshot.hpp"'),
            ])
            adapt('Include/QSMC/Data/QSMC_DataReadiness.mqh', 'host_data_readiness.hpp', [
                ('"../Core/', '"Include/QSMC/Core/'),
                ('"QSMC_MarketSnapshot.mqh"', '"host_market_snapshot.hpp"'),
                ('"QSMC_DataValidator.mqh"', '"host_data_validator.hpp"'),
                ('"QSMC_TimeframeManager.mqh"', '"Include/QSMC/Data/QSMC_TimeframeManager.mqh"'),
            ])
            adapt('Include/QSMC/Data/QSMC_MarketData.mqh', 'host_market_data.hpp', [
                ('MqlRates execRates[];', 'std::vector<MqlRates> execRates;'),
                ('MqlRates htfRates[];', 'std::vector<MqlRates> htfRates;'),
                ('MqlRates ltfRates[];', 'std::vector<MqlRates> ltfRates;'),
                ('MqlRates rates[];', 'std::vector<MqlRates> rates;'),
                ('m_provider.', 'm_provider->'),
                ('"../Core/', '"Include/QSMC/Core/'),
                ('"QSMC_DataProvider.mqh"', '"host_data_provider.hpp"'),
                ('"QSMC_MarketSnapshot.mqh"', '"host_market_snapshot.hpp"'),
                ('"QSMC_DataValidator.mqh"', '"host_data_validator.hpp"'),
                ('"QSMC_TimeframeManager.mqh"', '"Include/QSMC/Data/QSMC_TimeframeManager.mqh"'),
            ])
            cpp, binary = tmp_path/'data_integrity.cpp', tmp_path/'data_integrity'
            cpp.write_text(source)
            subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror',
                            '-Wno-unused-parameter','-I',tmp,'-I',str(ROOT),str(cpp),'-o',str(binary)],check=True)
            for case in ('snapshot_lifecycle','validation_readiness','provider_market_data'):
                with self.subTest(case=case):
                    subprocess.run([str(binary),case],check=True)


if __name__ == '__main__':
    unittest.main()
