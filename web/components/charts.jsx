"use client";
import { Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

const axis = { stroke: "#9aa0ae", fontSize: 12, tickLine: false, axisLine: false };
const tip = { contentStyle: { background: "#1c1f28", border: "1px solid #262a35", borderRadius: 10, color: "#e7e9ee" }, cursor: { fill: "rgba(139,92,246,.08)" } };

export function TrendChart({ data }) {
  return (
    <ResponsiveContainer width="100%" height={240}>
      <AreaChart data={data} margin={{ left: -20, right: 8, top: 8 }}>
        <defs><linearGradient id="gv" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#8b5cf6" stopOpacity={0.45} /><stop offset="100%" stopColor="#3b82f6" stopOpacity={0} /></linearGradient></defs>
        <CartesianGrid stroke="#262a35" vertical={false} />
        <XAxis dataKey="date" {...axis} /><YAxis allowDecimals={false} {...axis} />
        <Tooltip {...tip} />
        <Area type="monotone" dataKey="tickets" name="Tickets" stroke="#8b5cf6" strokeWidth={2} fill="url(#gv)" />
      </AreaChart>
    </ResponsiveContainer>
  );
}

export function BarsChart({ data, dataKey = "value", nameKey = "name", height = 240, unit = "", layout = "horizontal" }) {
  const vertical = layout === "vertical";
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} layout={layout} margin={{ left: vertical ? 10 : -20, right: 16, top: 8 }}>
        <CartesianGrid stroke="#262a35" horizontal={!vertical} vertical={vertical} />
        {vertical ? <><XAxis type="number" {...axis} unit={unit} /><YAxis type="category" dataKey={nameKey} width={120} {...axis} /></>
          : <><XAxis dataKey={nameKey} {...axis} /><YAxis {...axis} unit={unit} /></>}
        <Tooltip {...tip} formatter={(v) => `${v}${unit}`} />
        <Bar dataKey={dataKey} radius={vertical ? [0, 6, 6, 0] : [6, 6, 0, 0]} maxBarSize={44}>
          {data.map((d, i) => <Cell key={i} fill={d.color || "#8b5cf6"} />)}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
