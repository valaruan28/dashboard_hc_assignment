"""HC Productivity Dashboard - MT Business Analyst, Adira Multifinance.

Internal: Performance Appraisal (PA) frontliner Sales & Collection, Jan-Sep 2026.
Peers: benchmark multifinance 2021-2025 (8 perusahaan).
Jalankan: streamlit run app.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

st.set_page_config(page_title="HC Productivity Dashboard", page_icon="📊", layout="wide")

DATA = Path(__file__).parent / "data"
NAVY, ORANGE, TEAL, GREY = "#1F3864", "#E8590C", "#0C8599", "#868E96"
BAND_ORDER = {
    "usia_band": ["<=25", "26-30", "31-35", "36-40", "41-45", ">45", "NA"],
    "tenure_band": ["<=1 th", "1-3 th", "3-5 th", "5-10 th", ">10 th", "NA"],
}
DIMS = {
    "Fungsi": "fungsi", "Direktorat": "direktorat", "Level": "level", "Status kerja": "status",
    "Region": "region", "Gender": "gender", "Pendidikan": "edu", "Kelompok usia": "usia_band",
    "Masa kerja": "tenure_band", "Job": "job", "Lokasi kerja": "lokasi",
}


# ------------------------------------------------------------------ data
@st.cache_data
def load():
    p = pd.read_parquet(DATA / "pa_panel.parquet")
    e = pd.read_parquet(DATA / "employees.parquet")
    peers = pd.read_csv(DATA / "peers.csv")
    for c in p.select_dtypes("category").columns:
        p[c] = p[c].astype(str)
    for c in e.select_dtypes("category").columns:
        e[c] = e[c].astype(str)
    return p, e, peers


panel, emp, peers = load()
MONTHS = sorted(panel["m"].unique())


def seg(df, by):
    """Agregasi PA per dimensi: n eligible, avg, % high (5-6), % low (1-2)."""
    d = df.dropna(subset=["pa_v"])
    g = d.groupby(by, observed=True)["pa_v"]
    out = pd.DataFrame({
        "n": g.size(), "avg": g.mean(),
        "hi": g.apply(lambda s: (s >= 5).mean() * 100),
        "lo": g.apply(lambda s: (s <= 2).mean() * 100),
    }).reset_index()
    return out


def order_cat(df, col):
    if col in BAND_ORDER:
        df[col] = pd.Categorical(df[col], BAND_ORDER[col], ordered=True)
        df = df.sort_values(col)
    return df


def kpi(col, label, value, help_=None):
    col.metric(label, value, help=help_)


def fmt_int(x):
    return f"{int(x):,}".replace(",", ".")


def fmt_dec(x, d=2):
    return f"{x:.{d}f}".replace(".", ",")


# ------------------------------------------------------------------ sidebar
st.sidebar.title("Filter Internal")
st.sidebar.caption("Berlaku untuk tab Internal. Tab Peers punya kontrol sendiri.")
f_fungsi = st.sidebar.multiselect("Fungsi", sorted(panel.fungsi.unique()), default=sorted(panel.fungsi.unique()))
f_region = st.sidebar.multiselect("Region", sorted(panel.region.unique()), default=sorted(panel.region.unique()))
f_status = st.sidebar.multiselect("Status kerja", sorted(panel.status.unique()), default=sorted(panel.status.unique()))
f_level = st.sidebar.multiselect("Level", sorted(panel.level.unique()), default=sorted(panel.level.unique()),
                                 help="ASM (104 baris) di luar instruksi soal; hapus centang untuk mengecualikan.")
m0, m1 = st.sidebar.select_slider("Rentang bulan", options=MONTHS, value=(MONTHS[0], MONTHS[-1]))

mask = (
    panel.fungsi.isin(f_fungsi) & panel.region.isin(f_region) & panel.status.isin(f_status)
    & panel.level.isin(f_level) & (panel["m"] >= m0) & (panel["m"] <= m1)
)
fp = panel[mask]
elig = fp.dropna(subset=["pa_v"])

st.title("HC Productivity Dashboard")
st.caption("MT Business Analyst, Adira Multifinance | PA frontliner Sales & Collection Jan-Sep 2026 "
           f"(148.466 observasi, 21.445 karyawan) | Peers 2021-2025 | Terfilter: {fmt_int(len(fp))} observasi")

tabs = st.tabs(["Ringkasan", "Segmentasi", "Dinamika karyawan", "Pendorong PA", "Adira vs Peers", "Catatan data"])

# ------------------------------------------------------------------ tab 1
with tabs[0]:
    if elig.empty:
        st.warning("Tidak ada data untuk kombinasi filter ini.")
    else:
        mo = fp.groupby("m").agg(hc=("nip", "size"), avg=("pa_v", "mean")).reset_index()
        hi = elig.groupby("m")["pa_v"].apply(lambda s: (s >= 5).mean() * 100).rename("hi")
        lo = elig.groupby("m")["pa_v"].apply(lambda s: (s <= 2).mean() * 100).rename("lo")
        mo = mo.merge(hi, on="m").merge(lo, on="m")
        first, last = mo.iloc[0], mo.iloc[-1]
        c = st.columns(5)
        kpi(c[0], "Headcount (bulan terakhir)", fmt_int(last.hc), f"{mo.m.iloc[-1]}")
        c[1].metric("Pertumbuhan headcount", f"{(last.hc / first.hc - 1) * 100:+.1f}%".replace(".", ","),
                    help=f"{mo.m.iloc[0]} ke {mo.m.iloc[-1]}")
        c[2].metric("Rata-rata PA", fmt_dec(elig.pa_v.mean()),
                    delta=f"{last.avg - first.avg:+.2f}".replace(".", ",") + " awal-akhir")
        kpi(c[3], "High performer (PA 5-6)", f"{(elig.pa_v >= 5).mean() * 100:.1f}%".replace(".", ","))
        kpi(c[4], "Low performer (PA 1-2)", f"{(elig.pa_v <= 2).mean() * 100:.1f}%".replace(".", ","))

        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_bar(x=mo.m, y=mo.hc, name="Headcount", marker_color="rgba(31,56,100,.35)", secondary_y=False)
        fig.add_scatter(x=mo.m, y=mo.avg, name="Rata-rata PA", mode="lines+markers", line=dict(color=ORANGE, width=3),
                        secondary_y=True)
        fig.update_yaxes(title_text="Headcount", secondary_y=False)
        fig.update_yaxes(title_text="Avg PA", range=[2.5, 4.5], secondary_y=True)
        fig.update_layout(title="Headcount tumbuh, rata-rata PA relatif datar", height=380, margin=dict(t=50, b=20))
        st.plotly_chart(fig, width="stretch")

        a, b = st.columns(2)
        dist = elig.groupby(["fungsi", "pa_v"]).size().reset_index(name="n")
        dist["pct"] = dist.n / dist.groupby("fungsi").n.transform("sum") * 100
        f2 = px.bar(dist, x="pa_v", y="pct", color="fungsi", barmode="group", title="Distribusi PA per fungsi (%)",
                    color_discrete_map={"SALES": NAVY, "COLLECTION": TEAL}, labels={"pa_v": "PA", "pct": "%"})
        a.plotly_chart(f2, width="stretch")
        f3 = go.Figure()
        f3.add_scatter(x=mo.m, y=mo.hi, name="% High (5-6)", line=dict(color=TEAL, width=3))
        f3.add_scatter(x=mo.m, y=mo.lo, name="% Low (1-2)", line=dict(color=ORANGE, width=3))
        f3.update_layout(title="High vs Low performer per bulan (%)", yaxis_title="%")
        b.plotly_chart(f3, width="stretch")
        st.info("Interpretasi: pada populasi penuh, headcount naik 18,8% sementara rata-rata PA hanya bergerak dari 3,50 "
                "ke 3,53. Penjelasannya (mix effect) ada di tab Dinamika karyawan.")

# ------------------------------------------------------------------ tab 2
with tabs[1]:
    if elig.empty:
        st.warning("Tidak ada data untuk kombinasi filter ini.")
    else:
        c1, c2 = st.columns([1, 3])
        dim_name = c1.selectbox("Dimensi", list(DIMS), index=3, key="dim")
        min_n = c1.number_input("Minimum observasi", 0, 5000, 300 if dim_name in ("Job", "Lokasi kerja") else 0, step=50, key=f"minn_{dim_name}")
        top = c1.slider("Tampilkan maksimum kelompok", 5, 40, 15)
        dim = DIMS[dim_name]
        s = seg(elig, dim)
        s = s[s.n >= min_n]
        s = order_cat(s, dim)
        if dim not in BAND_ORDER:
            s = s.sort_values("avg", ascending=False)
        s = s.head(top) if dim not in BAND_ORDER else s
        fig = px.bar(s, x="avg", y=dim, orientation="h", text=s.avg.round(2), color="lo",
                     color_continuous_scale=["#0C8599", "#FFE8CC", "#E8590C"],
                     labels={"avg": "Rata-rata PA", "lo": "% Low"}, title=f"Rata-rata PA per {dim_name.lower()} (warna = % Low performer)")
        fig.update_layout(yaxis=dict(autorange="reversed"), height=max(320, 28 * len(s) + 120))
        fig.update_xaxes(range=[max(1, s.avg.min() - 0.4) if len(s) else 1, 6])
        c2.plotly_chart(fig, width="stretch")
        tbl = s.rename(columns={"n": "N eligible", "avg": "Avg PA", "hi": "% High", "lo": "% Low"})
        st.dataframe(tbl.style.format({"Avg PA": "{:.2f}", "% High": "{:.1f}", "% Low": "{:.1f}", "N eligible": "{:,.0f}"}),
                     width="stretch", hide_index=True)

        st.subheader("Heatmap dua dimensi")
        h1, h2, h3 = st.columns(3)
        rdim = h1.selectbox("Baris", list(DIMS), index=4)
        cdim = h2.selectbox("Kolom", list(DIMS), index=0)
        hmin = h3.number_input("Min observasi per sel", 0, 2000, 100, step=50)
        if rdim != cdim:
            hm = seg(elig, [DIMS[rdim], DIMS[cdim]])
            hm = hm[hm.n >= hmin]
            pv = hm.pivot(index=DIMS[rdim], columns=DIMS[cdim], values="avg")
            for d_ in (DIMS[rdim], DIMS[cdim]):
                if d_ in BAND_ORDER:
                    pv = pv.reindex([x for x in BAND_ORDER[d_] if x in pv.index]) if d_ == DIMS[rdim] else pv[[x for x in BAND_ORDER[d_] if x in pv.columns]]
            if len(pv):
                fh = px.imshow(pv.round(2), text_auto=True, aspect="auto", color_continuous_scale="RdYlGn", origin="upper",
                               title=f"Rata-rata PA: {rdim} x {cdim}")
                fh.update_layout(height=max(320, 30 * len(pv) + 140))
                st.plotly_chart(fh, width="stretch")
            else:
                st.caption("Tidak ada sel yang memenuhi minimum observasi.")
        else:
            st.caption("Pilih dimensi baris dan kolom yang berbeda.")

# ------------------------------------------------------------------ tab 3
with tabs[2]:
    ef = emp[emp.fungsi.isin(f_fungsi) & emp.region.isin(f_region) & emp.status.isin(f_status) & emp.level.isin(f_level)]
    st.caption("Pergerakan dihitung dari kehadiran karyawan antarbulan (Tgl Keluar kosong untuk semua baris, sehingga "
               "keluar = tidak muncul lagi di data). Atribut yang dipakai adalah atribut terakhir karyawan. "
               "Rentang bulan sidebar tidak berlaku di tab ini.")
    if ef.empty:
        st.warning("Tidak ada karyawan untuk kombinasi filter ini.")
    else:
        join = ef[ef.first_m != MONTHS[0]].groupby("first_m").size().reindex(MONTHS[1:], fill_value=0)
        lv = ef[ef.left].copy()
        lv["gone_m"] = lv.last_m.map(lambda x: MONTHS[MONTHS.index(x) + 1])
        leave = lv.groupby("gone_m").size().reindex(MONTHS[1:], fill_value=0)
        n_left = int(ef.left.sum())
        c = st.columns(4)
        c[0].metric("Karyawan unik", fmt_int(len(ef)))
        c[1].metric("Joiner (karyawan baru unik)", fmt_int(join.sum()))
        c[2].metric("Leaver (proxy)", fmt_int(n_left), help="Tidak muncul lagi di data bulan terakhir")
        c[3].metric("Attrition (% karyawan unik)", f"{n_left / len(ef) * 100:.1f}%".replace(".", ","))

        fm = go.Figure()
        fm.add_bar(x=MONTHS[1:], y=join.values, name="Joiners", marker_color=TEAL)
        fm.add_bar(x=MONTHS[1:], y=leave.values, name="Leavers", marker_color=ORANGE)
        fm.update_layout(barmode="group", title="Joiners vs leavers per bulan", height=340, margin=dict(t=50))
        st.plotly_chart(fm, width="stretch")

        a, b = st.columns(2)
        adim = a.selectbox("Attrition menurut", ["status", "fungsi", "level", "region", "tenure_band", "gender"],
                           format_func=lambda x: {"status": "Status kerja", "fungsi": "Fungsi", "level": "Level", "region": "Region",
                                                  "tenure_band": "Masa kerja", "gender": "Gender"}[x])
        at = ef.groupby(adim, observed=True).agg(n=("left", "size"), left=("left", "sum")).reset_index()
        at["rate"] = at.left / at.n * 100
        at = order_cat(at, adim) if adim in BAND_ORDER else at.sort_values("rate", ascending=False)
        fa = px.bar(at, x=adim, y="rate", text=at.rate.round(1), title="Attrition (%)", color_discrete_sequence=[ORANGE])
        a.plotly_chart(fa, width="stretch")
        ap = ef.dropna(subset=["last_pa"]).copy()
        ap["pa"] = ap.last_pa.round().astype(int)
        ap = ap[ap.pa.between(1, 6)].groupby("pa").agg(n=("left", "size"), left=("left", "sum")).reset_index()
        ap["rate"] = ap.left / ap.n * 100
        fb = px.bar(ap, x="pa", y="rate", text=ap.rate.round(1), title="Attrition menurut PA terakhir (%)",
                    color_discrete_sequence=[NAVY])
        b.plotly_chart(fb, width="stretch")
        l_pa = ef[ef.left].last_pa.mean()
        s_pa = ef[~ef.left].last_pa.mean()
        st.info(f"PA terakhir rata-rata leaver {fmt_dec(l_pa)} vs {fmt_dec(s_pa)} pada karyawan yang bertahan: "
                "attrition cenderung fungsional (karyawan berkinerja rendah lebih banyak keluar), tetapi tetap menambah beban rekrutmen.")

        st.subheader("Mix effect: kohort tetap vs total populasi")
        full_ids = set(ef[ef.n_months == len(MONTHS)].nip)
        pm = panel[panel.fungsi.isin(f_fungsi) & panel.region.isin(f_region) & panel.status.isin(f_status) & panel.level.isin(f_level)]
        tot = pm.groupby("m").pa_v.mean()
        coh = pm[pm.nip.isin(full_ids)].groupby("m").pa_v.mean()
        fx = go.Figure()
        fx.add_scatter(x=tot.index, y=tot.values, name="Total populasi", line=dict(color=ORANGE, width=3))
        fx.add_scatter(x=coh.index, y=coh.values, name=f"Kohort {len(MONTHS)} bulan penuh (n={fmt_int(len(full_ids))})",
                       line=dict(color=TEAL, width=3))
        fx.update_layout(height=340, yaxis_title="Avg PA", margin=dict(t=30))
        st.plotly_chart(fx, width="stretch")
        newest = pm[(pm.m == MONTHS[-1])]
        new_ids = set(ef[ef.first_m != MONTHS[0]].nip)
        nv = newest[newest.nip.isin(new_ids)].pa_v.mean()
        ov = newest[~newest.nip.isin(new_ids)].pa_v.mean()
        st.info(f"Pada {MONTHS[-1]}, karyawan baru (masuk setelah Januari) rata-rata PA {fmt_dec(nv)} vs {fmt_dec(ov)} karyawan "
                "existing. Gelombang rekrutmen mendilusi rata-rata total walau kohort lama membaik.")

# ------------------------------------------------------------------ tab 4
with tabs[3]:
    if elig.empty:
        st.warning("Tidak ada data untuk kombinasi filter ini.")
    else:
        st.caption("Eta-squared satu arah: porsi variasi PA individu yang dijelaskan oleh tiap atribut. "
                   "Pembanding 'chance' = (k-1)/(N-1), yaitu nilai yang muncul bila atribut tidak berhubungan dengan PA.")
        sst = ((elig.pa_v - elig.pa_v.mean()) ** 2).sum()
        rows = []
        for name, col in DIMS.items():
            g = elig.groupby(col, observed=True).pa_v
            ssb = (g.size() * (g.mean() - elig.pa_v.mean()) ** 2).sum()
            k = g.ngroups
            rows.append((name, ssb / sst * 100, (k - 1) / (len(elig) - 1) * 100, k))
        ev = pd.DataFrame(rows, columns=["Atribut", "Variasi dijelaskan (%)", "Chance (%)", "Jumlah kelompok"]).sort_values(
            "Variasi dijelaskan (%)", ascending=False)
        fe = go.Figure()
        fe.add_bar(y=ev.Atribut, x=ev["Variasi dijelaskan (%)"], orientation="h", name="Dijelaskan", marker_color=NAVY)
        fe.add_bar(y=ev.Atribut, x=ev["Chance (%)"], orientation="h", name="Chance-level", marker_color=GREY)
        fe.update_layout(barmode="group", yaxis=dict(autorange="reversed"), height=460, title="Variasi PA yang dijelaskan per atribut (%)")
        st.plotly_chart(fe, width="stretch")
        st.dataframe(ev.style.format({"Variasi dijelaskan (%)": "{:.2f}", "Chance (%)": "{:.2f}"}), hide_index=True, width="stretch")
        st.info("Pada populasi penuh, lokasi kerja menjelaskan sekitar 15% variasi PA, jauh di atas region (1,6%), status kerja (3,6%) "
                "dan masa kerja (5,4%); fungsi dan level hampir nol. Artinya perbedaan PA lebih mencerminkan kalibrasi penilai/cabang "
                "daripada atribut organisasi.")

        st.subheader("Lokasi kerja: tertinggi dan terendah")
        c1, c2 = st.columns([1, 3])
        mn = c1.slider("Minimum observasi", 50, 1000, 300, step=50)
        topn = c1.slider("Jumlah ditampilkan", 5, 20, 10)
        loc = seg(elig, ["region", "lokasi"])
        loc = loc[loc.n >= mn].sort_values("avg")
        show = pd.concat([loc.head(topn).assign(kelompok="Terendah"), loc.tail(topn).assign(kelompok="Tertinggi")])
        fl = px.bar(show, x="avg", y="lokasi", color="kelompok", orientation="h", hover_data=["region", "n", "lo"],
                    color_discrete_map={"Terendah": ORANGE, "Tertinggi": TEAL}, title=f"Lokasi dengan avg PA terendah/tertinggi (n >= {mn})")
        fl.update_layout(height=max(380, 24 * len(show) + 120))
        fl.update_xaxes(range=[max(1, show.avg.min() - 0.3), show.avg.max() + 0.2])
        c2.plotly_chart(fl, width="stretch")

# ------------------------------------------------------------------ tab 5
with tabs[4]:
    st.caption("Sumber: Benchmark_Multifinance_2021-2025 (file pengguna). Adira 2021-24 seri organik pra-merger Mandala; "
               "2025 adalah break in series. Nilai yang diduga salah/tidak comparable sudah dikosongkan (lihat tab Catatan data).")
    METRICS = {
        "NPAT per karyawan (Rp juta)": ("npat_hc", False), "Pendapatan per karyawan (Rp juta)": ("rev_hc", False),
        "Cost per karyawan (Rp juta)": ("cost_hc", True), "Pembiayaan baru per karyawan (Rp miliar)": ("af_hc", False),
        "Manpower % pendapatan": ("mp_rev", True), "Manpower / NPAT (x)": ("mp_npat", True), "NPAT margin": ("margin", False),
        "Karyawan": ("hc", False), "NPAT (Rp miliar)": ("npat", False), "Pendapatan (Rp miliar)": ("rev", False),
    }
    pr = peers.copy()
    pr["mp_rev"] *= 100
    pr["margin"] *= 100
    c1, c2 = st.columns(2)
    mname = c1.selectbox("Metrik", list(METRICS), index=0)
    year = c2.select_slider("Tahun", options=[2021, 2022, 2023, 2024, 2025], value=2024)
    mcol, lower_better = METRICS[mname]
    cur = pr[(pr.y == year)].dropna(subset=[mcol]).sort_values(mcol, ascending=lower_better)
    a, b = st.columns(2)
    if cur.empty:
        a.warning("Tidak ada data untuk metrik/tahun ini.")
    else:
        cur = cur.assign(warna=np.where(cur.co == "Adira", "Adira", "Peers"))
        fr = px.bar(cur, x=mcol, y="co", color="warna", orientation="h", text=cur[mcol].round(1),
                    color_discrete_map={"Adira": ORANGE, "Peers": NAVY}, title=f"{mname}, {year}")
        fr.update_layout(yaxis=dict(autorange="reversed"), showlegend=False, height=380)
        a.plotly_chart(fr, width="stretch")
        ad = cur[cur.co == "Adira"][mcol]
        md = cur[cur.co != "Adira"][mcol].median()
        if len(ad) and len(cur) > 1:
            rank = int((cur.co.tolist().index("Adira")) + 1)
            gap = (ad.iloc[0] / md - 1) * 100
            a.info(f"Adira {ad.iloc[0]:.1f} vs median peers {md:.1f} ({gap:+.0f}%), peringkat {rank} dari {len(cur)} "
                   f"({'nilai lebih rendah lebih baik' if lower_better else 'nilai lebih tinggi lebih baik'}).")
        elif not len(ad):
            a.info(f"Adira {year}: data metrik ini belum tersedia (perimeter pasca-merger atau data kosong).")
    tr = pr.dropna(subset=[mcol])
    ft = px.line(tr, x="y", y=mcol, color="co", markers=True, title=f"Tren {mname}",
                 labels={"y": "Tahun", mcol: mname, "co": ""})
    for t in ft.data:
        if t.name == "Adira":
            t.line.width = 5
            t.line.color = ORANGE
    ft.update_xaxes(dtick=1)
    b.plotly_chart(ft, width="stretch")

    st.subheader("Pertumbuhan kumulatif: headcount vs biaya vs output")
    spans = [("Adira", 2021, 2024), ("FIF", 2021, 2025), ("BCA Finance", 2021, 2025), ("BFI", 2021, 2025),
             ("MUF", 2021, 2025), ("SOF", 2022, 2024), ("MTF", 2021, 2023)]
    gr = []
    for co, y0, y1 in spans:
        g0 = peers[(peers.co == co) & (peers.y == y0)].iloc[0]
        g1 = peers[(peers.co == co) & (peers.y == y1)].iloc[0]
        row = {"Perusahaan": f"{co} {y0}-{y1}"}
        for lab, col in [("Headcount", "hc"), ("Manpower cost", "mp"), ("Pendapatan", "rev"), ("NPAT", "npat"), ("NPAT/HC", "npat_hc")]:
            row[lab] = (g1[col] / g0[col] - 1) * 100 if pd.notna(g0[col]) and pd.notna(g1[col]) else np.nan
        gr.append(row)
    gdf = pd.DataFrame(gr)
    gm = gdf.melt("Perusahaan", ["Headcount", "Manpower cost", "Pendapatan", "NPAT"], var_name="Komponen", value_name="%")
    fg = px.bar(gm, x="Perusahaan", y="%", color="Komponen", barmode="group",
                color_discrete_map={"Headcount": GREY, "Manpower cost": ORANGE, "Pendapatan": TEAL, "NPAT": NAVY})
    st.plotly_chart(fg, width="stretch")
    st.dataframe(gdf.style.format({c: "{:+.1f}" for c in gdf.columns[1:]}, na_rep="n/a"), hide_index=True, width="stretch")

    st.subheader("Korelasi pendorong produktivitas (pooled 2021-2025)")
    pp = peers.sort_values(["co", "y"]).copy()
    for k, n in [("hc", "hcg"), ("mp", "mpg"), ("rev", "rvg"), ("npat", "npg")]:
        pp[n] = pp[k] / pp.groupby("co")[k].shift(1) - 1
    pairs = [("AF/HC vs NPAT/HC", "af_hc", "npat_hc"), ("Revenue/HC vs NPAT/HC", "rev_hc", "npat_hc"),
             ("Cost/HC vs NPAT/HC", "cost_hc", "npat_hc"), ("Pertumbuhan HC vs pertumbuhan NPAT", "hcg", "npg"),
             ("Pertumbuhan manpower vs pertumbuhan pendapatan", "mpg", "rvg")]
    cr = []
    for nm, x, y in pairs:
        t = pp[[x, y]].dropna()
        cr.append((nm, t.corr().iloc[0, 1], len(t)))
    cdf = pd.DataFrame(cr, columns=["Pasangan", "r", "n"])
    fc = px.bar(cdf, x="r", y="Pasangan", orientation="h", text=cdf.r.round(2), color_discrete_sequence=[TEAL], range_x=[-1, 1])
    fc.update_layout(yaxis=dict(autorange="reversed"), height=300)
    st.plotly_chart(fc, width="stretch")
    st.caption("Korelasi bukan kausalitas; sampel kecil (n 19-26). Output per kepala (AF/HC, Rev/HC) paling selaras dengan laba per kepala, "
               "sedangkan penambahan headcount hanya berkorelasi lemah dengan pertumbuhan laba.")

    st.subheader("Simulator ilustratif: gap manpower % pendapatan Adira 2024")
    a24 = peers[(peers.co == "Adira") & (peers.y == 2024)].iloc[0]
    others = peers[(peers.y == 2024) & (peers.co != "Adira")].dropna(subset=["mp_rev"])
    med = others.mp_rev.median()
    share = st.slider("Porsi gap ke median peers yang ditutup (%)", 0, 100, 33)
    gap_pp = (a24.mp / a24.rev - med) * 100
    one_pp = a24.rev * 0.01
    saving = a24.rev * (gap_pp / 100) * share / 100
    c = st.columns(4)
    c[0].metric("Manpower % pendapatan Adira", f"{a24.mp / a24.rev * 100:.1f}%".replace(".", ","))
    c[1].metric("Median peers", f"{med * 100:.1f}%".replace(".", ","))
    c[2].metric("1 poin = Rp miliar", f"{one_pp:.0f}".replace(".", ","), f"{one_pp / a24.npat * 100:.1f}% NPAT".replace(".", ","))
    c[3].metric("Nilai skenario (Rp miliar)", f"{saving:.0f}", f"{saving / a24.npat * 100:.1f}% NPAT".replace(".", ","))
    st.caption("Bukan proyeksi: model bisnis peers berbeda (captive, ticket size, outsourcing) sehingga menutup gap penuh tidak realistis.")

    with st.expander("Data peers (setelah pembersihan)"):
        cols = ["co", "y", "hc", "mp", "rev", "npat", "af", "cost_hc", "rev_hc", "npat_hc", "af_hc", "mp_rev", "mp_npat", "margin"]
        st.dataframe(peers[cols].rename(columns={"co": "Perusahaan", "y": "Tahun"}), hide_index=True, width="stretch")
        st.download_button("Unduh CSV", peers[cols].to_csv(index=False).encode(), "peers_clean.csv", "text/csv")

# ------------------------------------------------------------------ tab 6
with tabs[5]:
    st.subheader("Definisi analitis")
    st.markdown(
        "- **Fungsi:** SSD = SALES; AR Management & Legal dan Collection & Legal = COLLECTION.\n"
        "- **PA valid:** skala 1-6. Nilai 0 (860 baris) dianggap tidak eligible. **High** = PA 5-6, **Low** = PA 1-2.\n"
        "- **Level:** SH = Supervisor, STAFF = Staff; ASM (104 baris) ditampilkan terpisah dan tidak dipakai untuk kesimpulan.\n"
        "- **Usia dan masa kerja** dihitung terhadap akhir bulan laporan."
    )
    st.subheader("Catatan kualitas data")
    st.markdown(
        "- 1.481 baris (827 karyawan) memiliki tanggal masuk setelah bulan laporan: masa kerja dikosongkan hanya untuk analisis masa kerja.\n"
        "- 16 baris berusia di bawah 18 tahun (tanggal lahir tidak valid): usia dikosongkan hanya untuk analisis usia.\n"
        "- Tgl Keluar kosong untuk semua baris, sehingga attrition adalah proxy dari hilangnya karyawan di bulan berikutnya.\n"
        "- Region Sumatera 3 baru muncul September 2026 (1.114 karyawan pindahan Sumatera 1 dan 2): tren region Sumatera tidak apple-to-apple.\n"
        "- **Peers:** NPAT MUF 2022-2023 identik dengan MTF dan dikeluarkan; manpower BFI 2025 sama dengan 2024 dan dikeluarkan; "
        "data MTF 2025 berbasis presentasi grup Bank Mandiri dan dikeluarkan; Adira 2025 pasca-merger Mandala (1 Okt 2025) diperlakukan "
        "sebagai break in series; BCA Finance 2024 terpengaruh integrasi BCA Multi Finance; BAF hampir tanpa data karyawan."
    )
    st.caption("Dibuat dari data internal PA Jan-Sep 2026 dan Benchmark_Multifinance_2021-2025. Angka ringkasan identik dengan file Excel dan PowerPoint.")
