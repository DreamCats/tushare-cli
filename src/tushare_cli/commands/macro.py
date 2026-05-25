"""宏观经济：利率、GDP/CPI/PPI、货币供应、社融、PMI、美国利率."""

from __future__ import annotations

from tushare_cli.common.client import call
from tushare_cli.common.formatters import emit

# ---------- 利率 ----------


def shibor(start_date: str | None, end_date: str | None, json_output: bool) -> None:
    """Shibor 利率（shibor）."""
    rows = call(
        "shibor",
        params={"start_date": start_date, "end_date": end_date},
        fields="date,on,1w,2w,1m,3m,6m,9m,1y",
    )
    emit(rows, json_output)


def lpr(start_date: str | None, end_date: str | None, json_output: bool) -> None:
    """LPR 贷款基础利率（lpr_data）."""
    rows = call(
        "lpr_data",
        params={"start_date": start_date, "end_date": end_date},
        fields="date,1y,5y",
    )
    emit(rows, json_output)


def libor(
    start_date: str | None,
    end_date: str | None,
    curr_type: str | None,
    json_output: bool,
) -> None:
    """Libor 利率（libor）."""
    rows = call(
        "libor",
        params={
            "start_date": start_date,
            "end_date": end_date,
            "curr_type": curr_type,
        },
        fields="date,curr_type,on,1w,1m,2m,3m,6m,12m",
    )
    emit(rows, json_output)


def hibor(start_date: str | None, end_date: str | None, json_output: bool) -> None:
    """Hibor 利率（hibor）."""
    rows = call(
        "hibor",
        params={"start_date": start_date, "end_date": end_date},
        fields="date,on,1w,2w,1m,2m,3m,6m,12m",
    )
    emit(rows, json_output)


# ---------- 国民经济 ----------


def gdp(start_q: str | None, end_q: str | None, json_output: bool) -> None:
    """国内生产总值（cn_gdp）。季度参数格式 YYYYQ4."""
    rows = call(
        "cn_gdp",
        params={"start_q": start_q, "end_q": end_q},
        fields=("quarter,gdp,gdp_yoy,pi,pi_yoy,si,si_yoy,ti,ti_yoy"),
    )
    emit(rows, json_output)


def cpi(start_m: str | None, end_m: str | None, json_output: bool) -> None:
    """居民消费价格指数（cn_cpi）。月份格式 YYYYMM."""
    rows = call(
        "cn_cpi",
        params={"start_m": start_m, "end_m": end_m},
        fields=(
            "month,nt_val,nt_yoy,nt_mom,nt_accu,town_val,town_yoy,town_mom,"
            "town_accu,cnt_val,cnt_yoy,cnt_mom,cnt_accu"
        ),
    )
    emit(rows, json_output)


def ppi(start_m: str | None, end_m: str | None, json_output: bool) -> None:
    """工业生产者出厂价格指数（cn_ppi）。"""
    rows = call(
        "cn_ppi",
        params={"start_m": start_m, "end_m": end_m},
        fields="month,ppi_yoy,ppi_mp_yoy,ppi_mp_qm_yoy,ppi_mp_rm_yoy,ppi_mp_p_yoy",
    )
    emit(rows, json_output)


# ---------- 金融 ----------


def money(start_m: str | None, end_m: str | None, json_output: bool) -> None:
    """货币供应量（cn_m）。"""
    rows = call(
        "cn_m",
        params={"start_m": start_m, "end_m": end_m},
        fields="month,m0,m0_yoy,m0_mom,m1,m1_yoy,m1_mom,m2,m2_yoy,m2_mom",
    )
    emit(rows, json_output)


def sf(start_m: str | None, end_m: str | None, json_output: bool) -> None:
    """社会融资增量（sf_month）。"""
    rows = call(
        "sf_month",
        params={"start_m": start_m, "end_m": end_m},
        fields=(
            "month,inc_month,inc_cumval,rmb_loan,for_loan,undis_acc,"
            "trust_loan,entrust_loan,corp_bonds,nonfinan_corp,gov_bonds"
        ),
    )
    emit(rows, json_output)


def pmi(start_m: str | None, end_m: str | None, json_output: bool) -> None:
    """采购经理指数（cn_pmi）。"""
    rows = call(
        "cn_pmi",
        params={"start_m": start_m, "end_m": end_m},
        fields=(
            "month,pmi010000,pmi010100,pmi010200,pmi010300,pmi010400,pmi010500,"
            "pmi020100,pmi030000"
        ),
    )
    emit(rows, json_output)


# ---------- 美国利率 ----------


def us_tycr(start_date: str | None, end_date: str | None, json_output: bool) -> None:
    """美国国债收益率曲线（us_tycr）."""
    rows = call(
        "us_tycr",
        params={"start_date": start_date, "end_date": end_date},
        fields="date,m1,m2,m3,m6,y1,y2,y3,y5,y7,y10,y20,y30",
    )
    emit(rows, json_output)


def us_trycr(start_date: str | None, end_date: str | None, json_output: bool) -> None:
    """美国国债实际收益率曲线（us_trycr）."""
    rows = call(
        "us_trycr",
        params={"start_date": start_date, "end_date": end_date},
        fields="date,y5,y7,y10,y20,y30",
    )
    emit(rows, json_output)


def us_tltr(start_date: str | None, end_date: str | None, json_output: bool) -> None:
    """美国国债长期利率（us_tltr）."""
    rows = call(
        "us_tltr",
        params={"start_date": start_date, "end_date": end_date},
        fields="date,ltc,cmt,e_factor",
    )
    emit(rows, json_output)
