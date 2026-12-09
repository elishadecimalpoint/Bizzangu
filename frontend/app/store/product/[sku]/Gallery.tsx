"use client";
import { useState } from "react";
import { ProductImage } from "@/components/ProductCard";

export function Gallery({ images, name }: { images: string[]; name: string }) {
  const [i, setI] = useState(0);
  const [zoom, setZoom] = useState<{ x: number; y: number } | null>(null);
  const src = images[i] || null;
  return (
    <div className="space-y-3 animate-fade-in">
      <div className="relative aspect-square overflow-hidden rounded-3xl bg-cocoa-50 ring-1 ring-cocoa-100"
        onMouseMove={(e) => { if (!src) return; const r = e.currentTarget.getBoundingClientRect(); setZoom({ x: ((e.clientX - r.left) / r.width) * 100, y: ((e.clientY - r.top) / r.height) * 100 }); }}
        onMouseLeave={() => setZoom(null)}>
        <div className="h-full w-full transition-transform duration-200" style={zoom ? { transform: "scale(1.8)", transformOrigin: `${zoom.x}% ${zoom.y}%` } : undefined}>
          <ProductImage src={src} name={name} />
        </div>
      </div>
      {images.length > 1 && (
        <div className="grid grid-cols-5 gap-3">
          {images.slice(0, 5).map((im, j) => (
            <button key={im} onClick={() => setI(j)} aria-label={`Image ${j + 1}`}
              className={`aspect-square overflow-hidden rounded-xl ring-2 transition ${i === j ? "ring-cocoa" : "ring-transparent opacity-70 hover:opacity-100"}`}>
              <ProductImage src={im} name={name} />
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
