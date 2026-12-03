#pragma once
// Host-only MQL compatibility shims for pure analytical headers.
// This file is test infrastructure; it is not deployed to MetaTrader.
#include <algorithm>
#include <cassert>
#include <cctype>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <limits>
#include <string>
#include <vector>

using string = std::string;
using datetime = long;
using ulong = unsigned long;
using ushort = unsigned short;

#define QSMC_TYPES_MQH
#define DBL_MAX std::numeric_limits<double>::max()

using ENUM_TIMEFRAMES = int;
const int PERIOD_CURRENT = 0;
const int PERIOD_M1 = 1;
const int PERIOD_M5 = 5;
const int PERIOD_M15 = 15;
const int PERIOD_H1 = 16385;
const int PERIOD_H4 = 16388;
const int PERIOD_D1 = 16408;
const int PERIOD_W1 = 32769;
const int PERIOD_MN1 = 49153;
inline int Period(){return PERIOD_M15;}
inline int PeriodSeconds(const int tf)
{
   if(tf == PERIOD_MN1) return 2592000;
   if(tf == PERIOD_W1) return 604800;
   if(tf == PERIOD_D1) return 86400;
   if(tf >= 16384) return (tf - 16384) * 3600;
   return tf > 0 ? tf * 60 : 0;
}

enum ENUM_QSMC_DIRECTION { QSMC_DIR_NONE = 0, QSMC_DIR_BUY = 1, QSMC_DIR_SELL = 2 };
enum ENUM_QSMC_BIAS { QSMC_BIAS_NEUTRAL = 0, QSMC_BIAS_BULLISH = 1, QSMC_BIAS_BEARISH = 2 };
enum ENUM_QSMC_RESULT
{
   QSMC_OK = 0, QSMC_ERR_INVALID_CONFIG, QSMC_ERR_NOT_INITIALIZED,
   QSMC_ERR_ALREADY_INITIALIZED, QSMC_ERR_INVALID_STATE, QSMC_ERR_MODULE_INIT,
   QSMC_ERR_TIMER, QSMC_ERR_DATA_NOT_READY, QSMC_ERR_DATA_INVALID,
   QSMC_ERR_SYMBOL_UNAVAILABLE, QSMC_ERR_TRADE_FORBIDDEN, QSMC_ERR_IDENTITY_COLLISION,
   QSMC_ERR_SAFETY_BLOCKED, QSMC_ERR_KILL_SWITCH, QSMC_ERR_RISK_LIMIT,
   QSMC_ERR_PREFLIGHT_REJECTED, QSMC_ERR_EXECUTION_DISABLED, QSMC_ERR_DUPLICATE_ORDER,
   QSMC_ERR_ORDER_REJECTED, QSMC_ERR_NO_DECISION, QSMC_ERR_INSUFFICIENT_DATA,
   QSMC_ERR_INTERNAL, QSMC_ERR_UNKNOWN
};

// Minimal config surface consumed by CQSMCScanners::ConfigureICT. The test
// does not include the full terminal-facing configuration validator.
struct SQSMCConfig
{
   bool sessions_enabled = true;
   int asia_start_minute = 120, asia_end_minute = 480;
   int london_start_minute = 540, london_end_minute = 720;
   int new_york_start_minute = 900, new_york_end_minute = 1080;
   double min_fvg_atr = 0.15;
};

struct SQSMCResult
{
   ENUM_QSMC_RESULT code = QSMC_OK;
   string message;
   void Clear() { code=QSMC_OK;message=""; }
   void Set(const ENUM_QSMC_RESULT value,const string &text) { code=value;message=text; }
   bool Ok() const { return code==QSMC_OK; }
};

struct MqlRates
{
   datetime time = 0;
   double open = 0.0, high = 0.0, low = 0.0, close = 0.0;
   long tick_volume = 0, spread = 0, real_volume = 0;
};
struct MqlDateTime
{
   int year = 0, mon = 0, day = 0, hour = 0, min = 0, sec = 0;
   int day_of_week = 0, day_of_year = 0;
};

inline datetime g_qsmc_host_now = 1704103200; // 2024-01-01 10:00:00 UTC
inline datetime TimeCurrent() { return g_qsmc_host_now; }
inline bool TimeToStruct(const datetime value, MqlDateTime &out)
{
   std::time_t raw = static_cast<std::time_t>(value);
   std::tm tm{};
#if defined(_WIN32)
   if(gmtime_s(&tm, &raw) != 0) return false;
#else
   if(gmtime_r(&raw, &tm) == nullptr) return false;
#endif
   out.year = tm.tm_year + 1900; out.mon = tm.tm_mon + 1; out.day = tm.tm_mday;
   out.hour = tm.tm_hour; out.min = tm.tm_min; out.sec = tm.tm_sec;
   out.day_of_week = tm.tm_wday; out.day_of_year = tm.tm_yday;
   return true;
}
inline datetime StructToTime(MqlDateTime value)
{
   std::tm tm{};
   tm.tm_year = value.year - 1900; tm.tm_mon = value.mon - 1; tm.tm_mday = value.day;
   tm.tm_hour = value.hour; tm.tm_min = value.min; tm.tm_sec = value.sec;
#if defined(_WIN32)
   return static_cast<datetime>(_mkgmtime(&tm));
#else
   return static_cast<datetime>(timegm(&tm));
#endif
}

inline int StringLen(const string &value) { return static_cast<int>(value.size()); }
inline int StringFind(const string &value, const string &needle, const int from = 0)
{
   const auto found = value.find(needle, static_cast<size_t>(from));
   return found == string::npos ? -1 : static_cast<int>(found);
}
inline string StringSubstr(const string &value, const int from, const int count = -1)
{
   return value.substr(static_cast<size_t>(from), count < 0 ? string::npos : static_cast<size_t>(count));
}
inline string IntegerToString(const long value) { return std::to_string(value); }
inline string DoubleToString(const double value, const int digits = 8)
{
   char buffer[128];
   std::snprintf(buffer, sizeof(buffer), "%.*f", digits, value);
   return buffer;
}
inline string TimeToString(const datetime, const int = 0) { return "host-time"; }
inline string StringFormat(const char *, ...) { return "formatted"; }
template<typename T> string EnumToString(const T) { return "enum"; }
inline string QSMC_DirectionToString(const ENUM_QSMC_DIRECTION value)
{
   return value == QSMC_DIR_BUY ? "BUY" : (value == QSMC_DIR_SELL ? "SELL" : "NONE");
}
inline string QSMC_BiasToString(const ENUM_QSMC_BIAS value)
{
   return value == QSMC_BIAS_BULLISH ? "BULLISH" : (value == QSMC_BIAS_BEARISH ? "BEARISH" : "NEUTRAL");
}
inline string QSMC_TfToString(const int tf) { return IntegerToString(tf); }

inline bool g_qsmc_fail_array_resize = false;
template<typename T> int ArraySize(const std::vector<T> &values) { return static_cast<int>(values.size()); }
template<typename T> int ArrayResize(std::vector<T> &values, const int count)
{
   if(count < 0 || g_qsmc_fail_array_resize) return -1;
   values.resize(static_cast<size_t>(count));
   return count;
}
template<typename T> void ArraySetAsSeries(std::vector<T> &, const bool) {}
template<typename T> void ArrayFree(std::vector<T> &values) { values.clear(); values.shrink_to_fit(); }

inline bool MathIsValidNumber(const double value) { return std::isfinite(value); }
template<typename T> auto MathAbs(const T value) { return std::abs(value); }
template<typename T> T MathMin(const T a, const T b) { return std::min(a, b); }
template<typename T> T MathMax(const T a, const T b) { return std::max(a, b); }
inline double MathRound(const double value) { return std::round(value); }
inline double MathFloor(const double value) { return std::floor(value); }
inline double MathCeil(const double value) { return std::ceil(value); }
template<typename... T> void Print(T...) {}

// Fake terminal surface for host-only provider/market-data tests.
struct MqlTick
{
   datetime time = 0;
   long time_msc = 0;
   double bid = 0.0, ask = 0.0, last = 0.0;
   ulong volume = 0;
};
const int SYMBOL_POINT=1,SYMBOL_SELECT=2,SYMBOL_DIGITS=3,SYMBOL_BID=4,SYMBOL_ASK=5;
const int SYMBOL_TRADE_TICK_VALUE=6,SYMBOL_TRADE_TICK_SIZE=7,SYMBOL_VOLUME_MIN=8;
const int SYMBOL_VOLUME_MAX=9,SYMBOL_VOLUME_STEP=10,SYMBOL_TRADE_STOPS_LEVEL=11;
const int SYMBOL_TRADE_FREEZE_LEVEL=12,SYMBOL_SPREAD=13;
const int SERIES_SYNCHRONIZED=14,SERIES_BARS_COUNT=15,SERIES_LASTBAR_DATE=16;
inline MqlTick g_qsmc_host_tick;
inline double g_qsmc_host_stream_bid=100.0,g_qsmc_host_stream_ask=100.25;
inline bool g_qsmc_host_series_synchronized=true;
inline int g_qsmc_host_last_error=0;
inline int g_qsmc_host_copy_limit=-1;
inline void MakeHostRates(std::vector<MqlRates> &rates,const int tf,const int count)
{
   rates.resize((size_t)count);
   int seconds=PeriodSeconds(tf);
   for(int i=0;i<count;i++)
   {
      MqlRates &r=rates[(size_t)i];r.time=g_qsmc_host_now-i*seconds;
      r.open=100.0;r.high=100.5;r.low=99.5;r.close=100.0;
      r.tick_volume=100;r.real_volume=0;r.spread=25;
   }
}
inline int CopyRates(const string &,const int tf,const int,const int count,std::vector<MqlRates> &rates)
{int n=(g_qsmc_host_copy_limit>=0?std::min(count,g_qsmc_host_copy_limit):count);MakeHostRates(rates,tf,n);return n;}
inline int CopyRates(const string &,const int tf,const datetime,const int count,std::vector<MqlRates> &rates)
{MakeHostRates(rates,tf,count);return count;}
inline long SeriesInfoInteger(const string &,const int tf,const int property)
{
   if(property==SERIES_SYNCHRONIZED)return g_qsmc_host_series_synchronized?1:0;
   if(property==SERIES_BARS_COUNT)return 500;
   if(property==SERIES_LASTBAR_DATE)return g_qsmc_host_now;
   return 0;
}
inline double SymbolInfoDouble(const string &,const int property)
{
   if(property==SYMBOL_POINT || property==SYMBOL_TRADE_TICK_SIZE)return 0.01;
   if(property==SYMBOL_BID)return g_qsmc_host_stream_bid;
   if(property==SYMBOL_ASK)return g_qsmc_host_stream_ask;
   if(property==SYMBOL_TRADE_TICK_VALUE)return 1.0;
   if(property==SYMBOL_VOLUME_MIN || property==SYMBOL_VOLUME_STEP)return 0.01;
   if(property==SYMBOL_VOLUME_MAX)return 100.0;
   return 0.0;
}
inline long SymbolInfoInteger(const string &,const int property)
{
   if(property==SYMBOL_SELECT)return 1;
   if(property==SYMBOL_DIGITS)return 2;
   if(property==SYMBOL_SPREAD)return 25;
   return 0;
}
inline bool SymbolInfoTick(const string &,MqlTick &tick){tick=g_qsmc_host_tick;return true;}
inline bool SymbolSelect(const string &,const bool){return true;}
inline void ResetLastError(){g_qsmc_host_last_error=0;}
inline int GetLastError(){return g_qsmc_host_last_error;}
inline void Sleep(const int){}
