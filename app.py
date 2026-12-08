import streamlit as st
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Wedge
from matplotlib.transforms import Affine2D
import math

st.set_page_config(layout="wide", page_title="Bend Restrictor 速算与形态预览")

# ---------------- 侧栏：项目输入 ----------------
with st.sidebar:
    st.header("管缆输入")
    OD_cable = st.number_input("管缆外径 OD_cable (mm)", value=80.0, step=1.0)
    tol = st.number_input("外径公差 tol (mm)", value=2.0, step=0.5)
    delta_oval = st.number_input("弯曲椭圆度增量 δ (mm)", value=3.0, step=0.5)
    MBR = st.number_input("管缆 MBR (mm)", value=1200.0, step=10.0)
    k_R = st.slider("锁定半径裕度 k_R", 1.05, 1.30, 1.15, 0.01)

    st.header("载荷与材料")
    M = st.number_input("设计弯矩 M (kN·m)", value=15.0, step=1.0)
    sigma_allow = st.number_input("许用应力 σ_allow (MPa)", value=15.0, step=1.0)
    SF = st.number_input("安全系数 SF", value=1.5, step=0.1)
    rho = st.number_input("密度 ρ (kg/m³)", value=1200.0, step=10.0)

    st.header("扫描与约束")
    L_min = st.number_input("L_min (mm)", value=100.0, step=10.0)
    L_max = st.number_input("L_max (mm)", value=300.0, step=10.0)
    dL = st.number_input("dL (mm)", value=10.0, step=1.0)
    t_min = st.number_input("t_min (mm)", value=8.0, step=1.0)
    t_max = st.number_input("t_max (mm)", value=30.0, step=1.0)
    dt = st.number_input("dt (mm)", value=1.0, step=0.5)
    theta_allow = st.slider("单节段允许转角 θ_allow (°)", 5.0, 20.0, 15.0, 0.5)
    OD_max = st.number_input("外径上限 OD_max (mm)", value=160.0, step=5.0)
    n_seg = st.slider("链式显示节段数", 2, 12, 6)

# ---------------- 核心速算链条 ----------------
ID = OD_cable + tol + delta_oval
R_lock = MBR * k_R
sigma_lim = sigma_allow / SF

# ---------------- 主区：L / t 交互滑块 ----------------
st.title("弯曲限制器速算链条 · 形态同步预览")
cL, cT = st.columns(2)
with cL:
    L = st.slider("节段长度 L (mm)", float(L_min), float(L_max),
                  float((L_min + L_max) / 2), float(dL))
with cT:
    t = st.slider("壁厚 t (mm)", float(t_min), float(t_max),
                  float((t_min + t_max) / 2), float(dt))

ratio = L / (2 * R_lock)
if ratio >= 1.0:
    st.error(f"当前 L={L:.0f} mm 在 R_lock={R_lock:.0f} mm 下几何无解（L > 2·R_lock）。请减小 L。")
    st.stop()

theta_rad = 2 * math.asin(ratio)
theta_deg = math.degrees(theta_rad)
OD = ID + 2 * t
I = math.pi * (OD**4 - ID**4) / 64
sigma = (M * 1e6) * (OD / 2) / I
mass_seg = rho * (math.pi / 4) * (OD**2 - ID**2) * L / 1e9

ok_theta = theta_deg <= theta_allow + 1e-9
ok_sigma = sigma <= sigma_lim + 1e-9
ok_OD = OD <= OD_max + 1e-9
PASS = ok_theta and ok_sigma and ok_OD

# ---------------- 指标卡 ----------------
m1, m2, m3, m4, m5, m6 = st.columns(6)
m1.metric("内径 ID", f"{ID:.1f} mm")
m2.metric("锁定半径 R_lock", f"{R_lock:.0f} mm")
m3.metric("单节段转角 θ_max", f"{theta_deg:.2f}°",
          delta=f"{theta_deg - theta_allow:+.1f}° vs 上限", delta_color="inverse")
m4.metric("外径 OD", f"{OD:.1f} mm")
m5.metric("弯曲应力 σ", f"{sigma:.2f} MPa",
          delta=f"{sigma - sigma_lim:+.2f} MPa vs 许用", delta_color="inverse")
m6.metric("单节段质量", f"{mass_seg:.2f} kg")

status = "✅ PASS" if PASS else "❌ FAIL"
st.markdown(f"### 当前构型：{status}  "
            f"（θ {'✓' if ok_theta else '✗'} | σ {'✓' if ok_sigma else '✗'} | OD {'✓' if ok_OD else '✗'}）")

# ---------------- 绘图函数 ----------------
def draw_segment(ax, L, ID, OD):
    ax.clear()
    y_out, y_in = OD / 2, ID / 2
    color = "#3A7BD5"
    ax.add_patch(Rectangle((0, -y_in), L, 2 * y_in, facecolor="white",
                           edgecolor="#888", lw=0.8, zorder=1))
    ax.add_patch(Rectangle((0, y_in), L, y_out - y_in, facecolor=color,
                           edgecolor="k", lw=0.8, alpha=0.9, zorder=2))
    ax.add_patch(Rectangle((0, -y_out), L, y_out - y_in, facecolor=color,
                           edgecolor="k", lw=0.8, alpha=0.9, zorder=2))
    r_ring = max((y_out - y_in) * 0.32, 1.0)
    cy = (y_in + y_out) / 2
    # 公头凸环（左端）
    ax.add_patch(Wedge((0, cy), r_ring, 90, 270, facecolor=color,
                       edgecolor="k", lw=0.8, zorder=3))
    ax.add_patch(Wedge((0, -cy), r_ring, 90, 270, facecolor=color,
                       edgecolor="k", lw=0.8, zorder=3))
    # 母头凹槽（右端）
    ax.add_patch(Wedge((L, cy), r_ring * 1.08, -90, 90, facecolor="white",
                       edgecolor="k", lw=0.8, zorder=3))
    ax.add_patch(Wedge((L, -cy), r_ring * 1.08, -90, 90, facecolor="white",
                       edgecolor="k", lw=0.8, zorder=3))
    ax.set_aspect("equal")
    pad = max(r_ring * 2.5, 3)
    ax.set_xlim(-pad, L + pad)
    ax.set_ylim(-y_out * 1.15, y_out * 1.15)
    ax.axhline(0, color="gray", lw=0.4, ls="--")
    ax.set_title("Single segment cross-section", fontsize=9)
    ax.set_xlabel("axial (mm)", fontsize=8); ax.set_ylabel("radial (mm)", fontsize=8)
    ax.tick_params(labelsize=7)

def draw_chain(ax, L, ID, OD, theta_deg, n_seg, R):
    ax.clear()
    theta = math.radians(theta_deg)
    def P(a):
        return np.array([R * math.sin(a), R - R * math.cos(a)])
    a_arr = np.linspace(0, n_seg * theta, 120)
    pts = np.array([P(a) for a in a_arr])
    ax.plot(pts[:, 0], pts[:, 1], color="gray", lw=0.8, ls="--", zorder=0)
    colors = ["#3A7BD5", "#5B9BD5"]
    for i in range(n_seg):
        a_c = (i + 0.5) * theta
        C = P(a_c)
        ang = math.degrees(a_c)
        rect = Rectangle((-L / 2, -OD / 2), L, OD, facecolor=colors[i % 2],
                         edgecolor="k", lw=0.6, alpha=0.92, zorder=2)
        rect.set_transform(Affine2D().rotate_deg(ang).translate(C[0], C[1]) + ax.transData)
        ax.add_patch(rect)
        hole = Rectangle((-L / 2, -ID / 2), L, ID, facecolor="white",
                         edgecolor="#999", lw=0.4, zorder=3)
        hole.set_transform(Affine2D().rotate_deg(ang).translate(C[0], C[1]) + ax.transData)
        ax.add_patch(hole)
    ax.set_aspect("equal")
    ax.set_title(f"Locked chain (R_lock={R:.0f} mm, θ={theta_deg:.1f}°/seg)", fontsize=9)
    ax.set_xlabel("x (mm)", fontsize=8); ax.set_ylabel("y (mm)", fontsize=8)
    ax.tick_params(labelsize=7); ax.grid(True, alpha=0.2)

def draw_design_space(ax, L_min, L_max, dL, t_min, t_max, dt,
                      ID, R_lock, M, sigma_lim, theta_allow, OD_max, L_cur, t_cur):
    ax.clear()
    Ls = np.arange(L_min, L_max + 1e-9, dL)
    ts = np.arange(t_min, t_max + 1e-9, dt)
    X, Y = np.meshgrid(Ls, ts)
    ratio = X / (2 * R_lock)
    valid = ratio < 1.0
    theta = np.where(valid, 2 * np.arcsin(np.clip(ratio, 0, 1)), np.nan)
    ODg = ID + 2 * Y
    Ig = np.pi * (ODg**4 - ID**4) / 64
    sig = (M * 1e6) * (ODg / 2) / Ig
    pass_mask = valid & (np.degrees(theta) <= theta_allow) & (sig <= sigma_lim) & (ODg <= OD_max)

    sc = ax.scatter(X[pass_mask], Y[pass_mask], c=sig[pass_mask], cmap="viridis",
                    s=30, edgecolors="k", linewidths=0.3, zorder=3)
    ax.scatter(X[~pass_mask], Y[~pass_mask], c="lightgray", s=14,
               marker="x", zorder=2)
    if pass_mask.any():
        ax.contour(X, Y, pass_mask.astype(float), levels=[0.5],
                   colors="red", linewidths=1.4, zorder=4)
    ax.scatter([L_cur], [t_cur], marker="*", s=320, c="red",
               edgecolors="k", linewidths=1.0, zorder=6, label="current")
    ax.set_xlabel("L (mm)", fontsize=8); ax.set_ylabel("t (mm)", fontsize=8)
    ax.set_title("Design space: color = σ, red contour = PASS boundary", fontsize=9)
    ax.tick_params(labelsize=7); ax.grid(True, alpha=0.25)
    plt.colorbar(sc, ax=ax, label="σ (MPa)", fraction=0.046, pad=0.02)
    ax.legend(fontsize=7, loc="upper right")

# ---------------- 三图布局 ----------------
colA, colB = st.columns(2)
figA, axA = plt.subplots(figsize=(5.2, 2.4))
draw_segment(axA, L, ID, OD)
figA.tight_layout()
colA.pyplot(figA)
plt.close(figA)

figB, axB = plt.subplots(figsize=(5.2, 3.2))
draw_chain(axB, L, ID, OD, theta_deg, n_seg, R_lock)
figB.tight_layout()
colB.pyplot(figB)
plt.close(figB)

figC, axC = plt.subplots(figsize=(11, 3.4))
draw_design_space(axC, L_min, L_max, dL, t_min, t_max, dt,
                  ID, R_lock, M, sigma_lim, theta_allow, OD_max, L, t)
figC.tight_layout()
st.pyplot(figC)
plt.close(figC)
