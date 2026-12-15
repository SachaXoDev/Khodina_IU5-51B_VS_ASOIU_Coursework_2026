#!/usr/bin/env python3
"""Render real simulation waveforms from VCD files to PNG (black & white)."""
import os
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def parse_vcd(path):
    scopes, ids, entries, changes = [], {}, [], defaultdict(list)
    t = 0
    with open(path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            if line.startswith("$scope"):
                scopes.append(line.split()[2])
            elif line.startswith("$upscope"):
                scopes.pop()
            elif line.startswith("$var"):
                parts = line.split()
                ids[parts[3]] = ("/".join(scopes), parts[4], int(parts[2]))
                entries.append((parts[3], "/".join(scopes), parts[4], int(parts[2])))
            elif line.startswith("#"):
                t = int(line[1:])
            elif line.startswith("$"):
                continue
            elif line[0] in "01xzXZ":
                ident = line[1:]
                if ident in ids:
                    changes[ident].append((t, line[0]))
            elif line[0] in "bB":
                value, ident = line[1:].split()[0], line.split()[1]
                if ident in ids:
                    changes[ident].append((t, value))
    return ids, entries, changes


def find(entries, path_suffix, name):
    for ident, path, sig, width in entries:
        if sig == name and path.endswith(path_suffix):
            return ident
    for ident, path, sig, width in entries:
        if sig == name:
            return ident
    raise KeyError(f"{path_suffix}/{name}")


def series(changes, t0, t1, width):
    """Numeric step series with the value held until the next change."""
    pts, cur, started = [], None, False
    for t, raw in changes:
        if t > t1:
            break
        v = value(raw, width)
        if v is None:
            continue
        if t < t0:
            cur = v
            continue
        if not started:
            cur = v if cur is None else cur
            pts.append((t0, cur))
            started = True
        pts.append((t, cur))
        pts.append((t, v))
        cur = v
    if not started and cur is not None:
        return [t0, t1], [cur, cur]
    if not pts:
        return [t0, t1], [0, 0]
    pts.append((t1, cur))
    return [p[0] for p in pts], [p[1] for p in pts]


def value(v, width):
    if v in "xzXZ":
        return None
    if set(v) <= {"0", "1"}:
        return int(v, 2)
    return None


def style(ax, label, unit=True):
    ax.set_ylabel(label, rotation=0, ha="right", va="center", fontsize=12)
    ax.grid(True, which="both", color="0.85", linewidth=0.6)
    ax.margins(x=0)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)


def plot_binary():
    ids, entries, ch = parse_vcd(os.path.join(BASE, "sim/waveform_binary_search.vcd"))
    sigs = [
        ("clk", "tb_binary_search", "clk"),
        ("PC", "tb_binary_search", "current_pc"),
        ("mem_re", "tb_binary_search/dut/u_cpu", "mem_re"),
        ("mem_we", "tb_binary_search/dut/u_cpu", "mem_we"),
        ("addr", "tb_binary_search/dut", "cpu_mem_addr"),
    ]
    re_ch = ch[find(entries, "tb_binary_search/dut/u_cpu", "mem_re")]
    t_first = next(t for t, v in re_ch if v == "1" and t > 100000)
    t0, t1 = t_first - 10000, t_first + 20000

    fig, axes = plt.subplots(len(sigs), 1, figsize=(10, 7.0), sharex=True,
                             gridspec_kw={"hspace": 0.18})
    for ax, (label, path, name) in zip(axes, sigs):
        ident = find(entries, path, name)
        width = ids[ident][2]
        raw = ch[ident]
        xs, ys = series(raw, t0, t1, width)
        ax.step([x / 1000.0 for x in xs], ys, where="post", color="black", linewidth=1.2)
        if width == 1:
            ax.set_yticks([0, 1])
            ax.set_ylim(-0.2, 1.2)
        else:
            ticks = sorted(set(int(v) for v in ys if v is not None))
            if 0 < len(ticks) <= 8:
                ax.set_yticks(ticks)
        style(ax, label)
    axes[-1].set_xlabel("Время, нс", fontsize=11)
    fig.align_ylabels(axes)
    out = os.path.join(BASE, "docs", "waveform_binary_search.png")
    fig.savefig(out, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(out)


def plot_sokoban():
    ids, entries, ch = parse_vcd(os.path.join(BASE, "sim/waveform_sokoban.vcd"))
    strobe_id = find(entries, "tb_sokoban", "ext_key_strobe")
    strobe = ch[strobe_id]
    moves_id = find(entries, "tb_sokoban", "ext_moves_count")
    moves_ch = ch[moves_id]
    t_key = next(t for t, v in strobe if v == "1" and t > 40000000)
    t_move = next(t for t, v in moves_ch if v == "10" and t > t_key)
    t0, t1 = t_key - 100000, t_move + 100000

    sigs = [
        ("key_strobe", "tb_sokoban", "ext_key_strobe"),
        ("key_avail", "tb_sokoban/dut/u_mmio", "key_available"),
        ("moves", "tb_sokoban", "ext_moves_count"),
        ("game_won", "tb_sokoban", "ext_game_won"),
    ]
    fig, axes = plt.subplots(len(sigs), 1, figsize=(10, 7.0), sharex=True,
                             gridspec_kw={"hspace": 0.18})
    for ax, (label, path, name) in zip(axes, sigs):
        ident = find(entries, path, name)
        width = ids[ident][2]
        raw = ch[ident]
        xs, ys = series(raw, t0, t1, width)
        ax.step([x / 1000.0 for x in xs], ys, where="post", color="black", linewidth=1.2)
        if width == 1:
            ax.set_yticks([0, 1])
            ax.set_ylim(-0.2, 1.2)
        else:
            ticks = sorted(set(int(v) for v in ys if v is not None))
            if 0 < len(ticks) <= 8:
                ax.set_yticks(ticks)
        style(ax, label)
    axes[-1].set_xlabel("Время, нс", fontsize=11)
    fig.align_ylabels(axes)
    out = os.path.join(BASE, "docs", "waveform_sokoban_input.png")
    fig.savefig(out, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(out)


if __name__ == "__main__":
    plot_binary()
    plot_sokoban()
