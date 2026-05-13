import os
import re
import time

import pandas as pd


# ============================================================
# 1. 网络与通用工具
# ============================================================

def _disable_requests_proxy():
    """
    避免 requests 读取系统代理导致 AkShare 请求异常。
    """
    proxy_keys = [
        "HTTP_PROXY",
        "HTTPS_PROXY",
        "ALL_PROXY",
        "http_proxy",
        "https_proxy",
        "all_proxy",
    ]

    for key in proxy_keys:
        os.environ.pop(key, None)

    os.environ["NO_PROXY"] = "*"
    os.environ["no_proxy"] = "*"


def _akshare_daily_symbol(stock_code, exchange=None):
    """
    AkShare stock_zh_a_daily 常用格式：
    深市：sz000333
    沪市：sh600519 / sh688012
    """
    code = str(stock_code).zfill(6)
    inferred_exchange = "sh" if code.startswith("6") else "sz"
    exchange = (exchange or inferred_exchange).lower()
    if code.startswith("6") and exchange != "sh":
        exchange = "sh"
    elif code.startswith(("0", "3")) and exchange != "sz":
        exchange = "sz"
    return f"{exchange}{code}"


def _rename_columns(df):
    """
    统一 AkShare 返回字段。

    注意：
    AkShare 不同版本、不同接口返回的日期字段并不完全一致。
    Sina daily 有时会返回 date，有时日期在 index，有时字段名可能是 day。
    """
    names = {
        # 日期
        "日期": "date",
        "交易日期": "date",
        "时间": "date",
        "date": "date",
        "day": "date",
        "trade_date": "date",
        "datetime": "date",

        # 收盘价
        "收盘": "close",
        "收盘价": "close",
        "close": "close",

        # 流通股本 / 流通市值
        "流通股本": "float_share",
        "流通股": "float_share",
        "outstanding_share": "float_share",
        "outstanding": "float_share",
        "流通市值": "float_market_value",
    }

    return df.rename(
        columns={
            col: names[str(col).strip()]
            for col in df.columns
            if str(col).strip() in names
        }
    )


def _looks_like_date_series(series, threshold=0.6):
    """
    判断某一列是否大概率是日期列。
    """
    if series is None:
        return False

    parsed = pd.to_datetime(series, errors="coerce")
    if len(parsed) == 0:
        return False

    valid_ratio = parsed.notna().mean()
    if valid_ratio < threshold:
        return False

    # 避免把纯数字 index 误判为 1970 年附近的时间戳
    years = parsed.dropna().dt.year
    if years.empty:
        return False

    return years.between(1990, 2100).mean() > threshold


def _prepare_daily_df(raw_df, source_name="daily"):
    """
    规范化 AkShare 日频行情数据。

    关键修复：
    1. 不再使用 reset_index(drop=True) 直接丢弃 index；
    2. 无论日期在 index、date、日期、day、trade_date，都尽量识别为 date；
    3. 如果无法识别 date/close，会输出当前字段，方便继续定位。
    """
    if raw_df is None or raw_df.empty:
        raise ValueError(f"{source_name} 未返回有效数据。")

    df = raw_df.copy()
    df.columns = [str(col).strip() for col in df.columns]

    # 先保留 index。若日期在 index 中，这一步会把日期变成普通列。
    df = df.reset_index()

    # 标准化常见字段名
    df = _rename_columns(df)

    # 避免 reset_index 后出现重复列名，例如原本已有 date，index 也被识别成 date
    df = df.loc[:, ~df.columns.duplicated()].copy()

    # 如果还没有 date，逐列自动识别日期列
    if "date" not in df.columns:
        for col in df.columns:
            if _looks_like_date_series(df[col]):
                df = df.rename(columns={col: "date"})
                break

    # 如果还没有 close，尝试用小写字段名再识别一次
    if "close" not in df.columns:
        lower_map = {str(col).strip().lower(): col for col in df.columns}
        if "close" in lower_map:
            df = df.rename(columns={lower_map["close"]: "close"})

    if "date" not in df.columns or "close" not in df.columns:
        sample = df.head(3).to_string(index=False)
        raise ValueError(
            f"{source_name} 缺少 date 或 close 字段，当前字段：{df.columns.tolist()}\n"
            f"前三行数据：\n{sample}"
        )

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["close"] = pd.to_numeric(df["close"], errors="coerce")

    df = df.dropna(subset=["date", "close"]).sort_values("date").reset_index(drop=True)

    if df.empty:
        raise ValueError(f"{source_name} 日期或收盘价清洗后为空。")

    return df


def _call_with_retries(func, retries=3, sleep_seconds=2):
    """
    对 AkShare 网络接口做简单重试。
    """
    last_error = None

    for i in range(retries):
        try:
            return func()
        except Exception as e:
            last_error = e
            if i < retries - 1:
                time.sleep(sleep_seconds * (i + 1))

    raise last_error


def _parse_share_number(value):
    """
    将 AkShare 返回的流通股本转换为“股”。

    兼容：
    - 1090000000
    - "1090000000"
    - "10.9亿"
    - "10.9亿股"
    - "109000万"
    """
    if pd.isna(value):
        return None

    s = str(value).replace(",", "").strip()
    s = s.replace("股", "").replace(" shares", "").strip()

    match = re.search(r"([-+]?\d+(\.\d+)?)", s)
    if not match:
        return None

    num = float(match.group(1))

    if "万亿" in s:
        num *= 1e12
    elif "亿" in s:
        num *= 1e8
    elif "万" in s:
        num *= 1e4

    return num


# ============================================================
# 2. 获取行情数据
# ============================================================

def _fetch_daily_from_sina_with_float_share(stock_code, start, end, exchange=None):
    """
    优先使用 Sina 日频接口。

    输出字段：
    - date
    - close
    - float_share

    注意：
    Sina 接口不一定返回历史流通股本。如果没有，则 float_share 为缺失值，
    后续会用当前流通股本作为近似兜底。
    """
    import akshare as ak

    symbol = _akshare_daily_symbol(stock_code, exchange)

    raw_daily = _call_with_retries(
        lambda: ak.stock_zh_a_daily(
            symbol=symbol,
            start_date=start,
            end_date=end,
            adjust="",
        ),
        retries=3,
        sleep_seconds=2,
    )

    daily = _prepare_daily_df(raw_daily, source_name="Sina 日频行情")

    if "float_share" in daily.columns:
        daily["float_share"] = daily["float_share"].map(_parse_share_number)
    else:
        daily["float_share"] = pd.NA

    return daily[["date", "close", "float_share"]].reset_index(drop=True)


def _fetch_daily_close_from_eastmoney(stock_code, start, end):
    """
    备用方案：使用 EastMoney 日频行情，只取收盘价。
    这个接口通常没有流通股本字段。
    """
    import akshare as ak

    code = str(stock_code).zfill(6)

    raw_daily = _call_with_retries(
        lambda: ak.stock_zh_a_hist(
            symbol=code,
            period="daily",
            start_date=start,
            end_date=end,
            adjust="",
        ),
        retries=3,
        sleep_seconds=2,
    )

    daily = _prepare_daily_df(raw_daily, source_name="EastMoney 日频行情")

    daily = daily[["date", "close"]].copy()
    daily["float_share"] = pd.NA

    return daily.reset_index(drop=True)


def _fetch_float_share(stock_code, retries=3, sleep_seconds=2):
    """
    获取当前流通股本，单位：股。

    这是兜底方案。
    只有当日频行情中没有 historical outstanding_share 时才会调用。
    """
    import akshare as ak

    code = str(stock_code).zfill(6)
    last_error = None

    # 方法一：个股信息
    for i in range(retries):
        try:
            try:
                info = ak.stock_individual_info_em(symbol=code, timeout=30)
            except TypeError:
                # 兼容部分 AkShare 版本不支持 timeout 参数
                info = ak.stock_individual_info_em(symbol=code)

            if info.empty:
                raise ValueError(f"AkShare 未返回 {code} 的个股信息。")

            info = info.copy()
            info.columns = [str(col).strip() for col in info.columns]

            item_col = "item" if "item" in info.columns else "项目"
            value_col = "value" if "value" in info.columns else "值"

            if item_col not in info.columns or value_col not in info.columns:
                raise ValueError(f"个股信息字段异常，当前字段：{info.columns.tolist()}")

            row = info[info[item_col].astype(str).str.contains("流通股", na=False)]

            if row.empty:
                raise ValueError(f"个股信息中未找到“流通股”字段，当前内容：\n{info}")

            float_share = _parse_share_number(row.iloc[0][value_col])

            if float_share is None or float_share <= 0:
                raise ValueError(f"流通股本解析失败，原始值：{row.iloc[0][value_col]}")

            return float_share

        except Exception as e:
            last_error = e
            time.sleep(sleep_seconds * (i + 1))

    # 方法二：实时行情中用 流通市值 / 最新价 反推
    try:
        spot = _call_with_retries(
            lambda: ak.stock_zh_a_spot_em(),
            retries=3,
            sleep_seconds=2,
        )

        if spot.empty:
            raise ValueError("AkShare 实时行情接口未返回数据。")

        spot = spot.copy()
        spot["代码"] = spot["代码"].astype(str).str.zfill(6)

        row = spot[spot["代码"] == code]

        if row.empty:
            raise ValueError(f"实时行情中未找到股票代码 {code}。")

        row = row.iloc[0]

        close_now = pd.to_numeric(row["最新价"], errors="coerce")
        float_market_value = pd.to_numeric(row["流通市值"], errors="coerce")

        if pd.isna(close_now) or close_now <= 0:
            raise ValueError(f"最新价异常：{row['最新价']}")

        if pd.isna(float_market_value) or float_market_value <= 0:
            raise ValueError(f"流通市值异常：{row['流通市值']}")

        float_share = float_market_value / close_now

        if float_share <= 0:
            raise ValueError("通过 流通市值 / 最新价 反推流通股本失败。")

        print(f"提示：{code} 使用备用接口反推当前流通股本。")

        return float_share

    except Exception as fallback_error:
        raise ConnectionError(
            f"无法获取 {code} 的流通股本。\n"
            f"主接口错误：{last_error}\n"
            f"备用接口错误：{fallback_error}"
        )


# ============================================================
# 3. 对外主函数：日频市值 / 周频市值
# ============================================================

def fetch_daily_marketcap(stock_code, start_date, end_date, exchange=None):
    """
    获取日频流通市值。

    计算方法：
    流通市值 = 流通股本 × 收盘价

    优先级：
    1. 先尝试 stock_zh_a_daily；
    2. 若 Sina 有 close 但没有 float_share，则保留 Sina close；
    3. 若 Sina close 也失败，再尝试 EastMoney close；
    4. 若没有 historical float_share，则使用当前流通股本作为近似。
    """
    _disable_requests_proxy()

    start = pd.to_datetime(start_date).strftime("%Y%m%d")
    end = pd.to_datetime(end_date).strftime("%Y%m%d")

    errors = []
    daily = None

    # --------------------------------------------------------
    # 1. 优先尝试 Sina daily
    # --------------------------------------------------------
    try:
        daily = _fetch_daily_from_sina_with_float_share(
            stock_code=stock_code,
            start=start,
            end=end,
            exchange=exchange,
        )

        # 如果 Sina 返回了历史流通股本，直接计算
        if not daily.empty and daily["float_share"].notna().any():
            daily["float_share"] = pd.to_numeric(daily["float_share"], errors="coerce")
            daily["float_share"] = daily["float_share"].ffill().bfill()
            daily = daily.dropna(subset=["float_share"]).copy()
    except Exception as e:
        errors.append(f"Sina daily 获取失败：{e}")
        daily = None

    # --------------------------------------------------------
    # 2. 如果 Sina 连 close 都拿不到，再使用 EastMoney daily close
    # --------------------------------------------------------
    if daily is None or daily.empty:
        try:
            daily = _fetch_daily_close_from_eastmoney(
                stock_code=stock_code,
                start=start,
                end=end,
            )
        except Exception as e:
            errors.append(f"EastMoney daily 获取失败：{e}")
            raise ConnectionError(
                "无法获取日频收盘价，不能计算市值。\n"
                + "\n".join(str(x) for x in errors)
            )

    if daily.empty:
        raise ValueError("未能获取有效的日频行情数据，无法计算市值。")

    # --------------------------------------------------------
    # 3. 如果没有 historical float_share，就调用当前流通股本兜底
    # --------------------------------------------------------
    if "float_share" not in daily.columns or daily["float_share"].isna().all():
        errors.append("日频行情未返回有效 historical float_share，使用当前流通股本近似。")
        float_share = _fetch_float_share(stock_code)
        daily["float_share"] = float_share
    else:
        daily["float_share"] = pd.to_numeric(daily["float_share"], errors="coerce")
        daily["float_share"] = daily["float_share"].ffill().bfill()

        if daily["float_share"].isna().all():
            errors.append("historical float_share 清洗后为空，使用当前流通股本近似。")
            float_share = _fetch_float_share(stock_code)
            daily["float_share"] = float_share

    daily = daily.dropna(subset=["date", "close", "float_share"]).copy()

    daily["marketcap_yiyuan"] = daily["close"] * daily["float_share"] / 1e8

    if daily.empty:
        raise ValueError("未能计算出有效市值数据。")

    return daily[
        [
            "date",
            "close",
            "float_share",
            "marketcap_yiyuan",
        ]
    ].reset_index(drop=True)


def to_weekly_last_trade_day(daily_df):
    """
    将日频数据转换为周频数据。

    规则：
    每周保留该周最后一个实际交易日，不强制必须是周五。
    """
    weekly = daily_df.copy()
    weekly["date"] = pd.to_datetime(weekly["date"], errors="coerce")
    weekly = weekly.dropna(subset=["date"]).sort_values("date")

    if weekly.empty:
        raise ValueError("日频数据为空，无法转换为周频数据。")

    weekly["week"] = weekly["date"].dt.to_period("W-FRI")

    return (
        weekly.groupby("week", as_index=False)
        .tail(1)
        .drop(columns=["week"])
        .reset_index(drop=True)
    )


def fetch_weekly_marketcap(stock_code, start_date, end_date, exchange=None):
    """
    获取周频流通市值。

    统计频率：
    每周最后一个交易日。

    市值计算：
    流通股本 × 收盘价。
    """
    daily = fetch_daily_marketcap(stock_code, start_date, end_date, exchange)
    return to_weekly_last_trade_day(daily)


# ============================================================
# 4. 兼容旧脚本函数名
# ============================================================

def build_akshare_symbol(stock_code, exchange=None):
    """
    兼容旧脚本里的 build_akshare_symbol。
    """
    return _akshare_daily_symbol(stock_code, exchange)


def get_current_float_share(stock_code):
    """
    兼容旧脚本里的 get_current_float_share。
    """
    return _fetch_float_share(stock_code)


def load_daily_float_marketcap(stock_code, exchange, start_date, end_date):
    """
    兼容旧脚本里的 load_daily_float_marketcap。

    旧脚本通常需要字段：
    - date
    - close
    - outstanding_share
    - float_marketcap_yuan
    - float_marketcap_yiyuan
    """
    daily = fetch_daily_marketcap(
        stock_code=stock_code,
        start_date=start_date,
        end_date=end_date,
        exchange=exchange,
    )

    out = daily.rename(
        columns={
            "float_share": "outstanding_share",
            "marketcap_yiyuan": "float_marketcap_yiyuan",
        }
    )

    out["float_marketcap_yuan"] = out["float_marketcap_yiyuan"] * 1e8

    return out[
        [
            "date",
            "close",
            "outstanding_share",
            "float_marketcap_yuan",
            "float_marketcap_yiyuan",
        ]
    ].reset_index(drop=True)
