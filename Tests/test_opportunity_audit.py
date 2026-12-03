#!/usr/bin/env python3
"""Host fault injection for audit I/O, not a MetaTrader filesystem test."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which('g++'), 'host C++ compiler unavailable')
class OpportunityAuditTests(unittest.TestCase):
    def test_failures_are_reported_and_handles_closed(self):
        source = r'''
#include "Tests/Harness/host_analysis_shims.hpp"
using uint=unsigned int;
const int INVALID_HANDLE=-1, FILE_READ=1, FILE_WRITE=2, FILE_CSV=4, FILE_ANSI=8;
const int FILE_SHARE_READ=16, FILE_SHARE_WRITE=32, TIME_DATE=1, TIME_MINUTES=2;
// SEEK_END is supplied by the C runtime and has the same test value.
int mode=0, closes=0;long fakeSize=0;
bool FolderCreate(const char*) {return true;}
int FileOpen(const string&,int,char) {return mode==1?INVALID_HANDLE:1;}
long FileSize(int) {return fakeSize;}
void FileClose(int) {closes++;}
bool FileSeek(int,int,int) {return mode!=2;}
template<typename... Args> uint FileWrite(int,Args...) {return mode==3?0:12;}
void FileFlush(int) {if(mode==4)g_qsmc_host_last_error=100;}
#include "host_opportunity_audit.hpp"
bool Append(CQSMCOpportunityAuditLog &log)
{return log.Append(1,"XAUUSD",PERIOD_M15,"model","ACCEPTED","stage",QSMC_DIR_BUY,
                   50,100,1,QSMC_BIAS_BULLISH,"session",false,false,1,0,100,101,99,0,"reason");}
int main()
{
  CQSMCOpportunityAuditLog log;
  mode=3;assert(!log.Init(1) && closes==1 && !log.Ready());
  mode=4;assert(!log.Init(1) && closes==2 && !log.Ready());
  mode=0;assert(log.Init(1) && closes==3 && log.Ready());fakeSize=1;
  for(int fail=1;fail<=4;fail++)
  {int before=closes;mode=fail;assert(!Append(log));assert(!log.LastError().empty());
   assert(closes==before+(fail==1?0:1));}
  mode=0;assert(Append(log));assert(log.LastError().empty());
}
'''
        with tempfile.TemporaryDirectory() as directory:
            cpp = Path(directory) / 'audit.cpp'
            binary = Path(directory) / 'audit'
            cpp.write_text(source)
            header = (ROOT/'Include/QSMC/Infrastructure/QSMC_OpportunityAudit.mqh').read_text()
            header = header.replace('QSMC_FILE_FOLDER+', 'string(QSMC_FILE_FOLDER)+')
            header = header.replace('"../Core/', '"Include/QSMC/Core/')
            (Path(directory) / 'host_opportunity_audit.hpp').write_text(header)
            subprocess.run(['g++', '-std=c++17', '-Wall', '-Wextra', '-Werror',
                            '-Wno-unused-parameter', '-I', directory, '-I', str(ROOT), str(cpp), '-o', str(binary)], check=True)
            subprocess.run([str(binary)], check=True)
