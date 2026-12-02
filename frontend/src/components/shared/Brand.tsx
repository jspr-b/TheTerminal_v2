"use client";

/** A brand logo on its colour tile (icons: Simple Icons, white). */
export default function Brand({ name, bg, size = 22 }: { name: string; bg: string; size?: number }) {
  return (
    <span className="inline-grid flex-none place-items-center rounded-[7px]" style={{ width: size, height: size, background: bg }}>
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src={`/brands/${name}.svg`} alt="" width={Math.round(size * 0.58)} height={Math.round(size * 0.58)} />
    </span>
  );
}

