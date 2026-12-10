import React, { useEffect, useRef } from "react";
import L from "leaflet";
import type { LostFoundItem, MatchRecord } from "../types";

function iconFor(color: string, ring: string, label: string) {
  return L.divIcon({
    className: "detective-marker",
    html: `<div style="width:26px;height:26px;border-radius:9999px;background:${color};border:2px solid ${ring};box-shadow:0 0 12px ${color}99;display:flex;align-items:center;justify-content:center;color:#fff;font-size:10px;font-weight:800;font-family:JetBrains Mono,monospace">${label}</div>`,
    iconSize: [26, 26],
    iconAnchor: [13, 13],
  });
}

export const DetectiveMap: React.FC<{
  items: LostFoundItem[];
  matches: MatchRecord[];
  heightClass?: string;
}> = ({ items, matches, heightClass = "h-[520px]" }) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const layerRef = useRef<L.LayerGroup | null>(null);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;
    const map = L.map(containerRef.current, {
      center: [12.8235, 77.5112],
      zoom: 16,
    });
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 19,
    }).addTo(map);
    const group = L.layerGroup().addTo(map);
    mapRef.current = map;
    layerRef.current = group;
    return () => {
      map.remove();
      mapRef.current = null;
      layerRef.current = null;
    };
  }, []);

  useEffect(() => {
    const group = layerRef.current;
    const map = mapRef.current;
    if (!group || !map) return;
    setTimeout(() => map.invalidateSize(), 80);
    group.clearLayers();

    const byId = Object.fromEntries(items.map((i) => [i.id, i]));

    matches.forEach((m) => {
      const l = byId[m.lost_item_id];
      const f = byId[m.found_item_id];
      if (!l || !f) return;
      const lineColor = m.status === "recovered" ? "#10b981" : m.status === "verified" ? "#22d3ee" : "#f59e0b";
      const line = L.polyline(
        [
          [l.latitude, l.longitude],
          [f.latitude, f.longitude],
        ],
        { color: lineColor, weight: 3, dashArray: "6 5", opacity: 0.9 }
      );
      line.bindPopup(
        `<div style="font-size:12px"><b>${m.match_code} (${m.overall_score}% Match)</b><br/>${m.lost_code} ↔ ${m.found_code}<br/>Status: ${m.status.toUpperCase()}</div>`
      );
      line.addTo(group);
    });

    items.forEach((it) => {
      const isLost = it.item_type === "lost";
      const marker = L.marker([it.latitude, it.longitude], {
        icon: iconFor(isLost ? "#e11d48" : "#0891b2", isLost ? "#fecdd3" : "#a5f3fc", isLost ? "L" : "F"),
      });
      marker.bindPopup(
        `<div style="min-width:190px;font-size:12px">
          <div style="color:${isLost ? "#fb7185" : "#22d3ee"};font-family:monospace;font-weight:700">${it.item_code} • ${it.item_type.toUpperCase()}</div>
          <div style="font-weight:700;margin:3px 0">${it.title}</div>
          <div style="color:#94a3b8">${it.location_name}</div>
          <div style="color:#cbd5e1;margin-top:3px">Status: <b>${it.status.toUpperCase()}</b></div>
        </div>`
      );
      marker.addTo(group);
    });
  }, [items, matches]);

  return (
    <div className="overflow-hidden rounded-2xl border border-slate-800 bg-[#0b1020]">
      <div ref={containerRef} className={`w-full ${heightClass}`} />
      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-800 bg-[#0e1424] px-4 py-2 text-xs text-slate-400">
        <div className="flex items-center gap-4">
          <span className="flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-rose-600" /> Lost Report (L)
          </span>
          <span className="flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-cyan-600" /> Found Item (F)
          </span>
          <span className="flex items-center gap-1.5">
            <span className="h-0.5 w-5 border-t-2 border-dashed border-amber-400" /> AI Candidate Link
          </span>
        </div>
        <span>Spatial proximity &amp; temporal plausibility feed the Cross-Modal Matchmaker</span>
      </div>
    </div>
  );
};
