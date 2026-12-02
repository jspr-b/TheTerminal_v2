"use client";

import Nango from "@nangohq/frontend";
import { useState } from "react";
import Brand from "@/components/shared/Brand";
import { MERCHANT_KEY, completeOnboarding, startOnboarding } from "@/lib/api";

const SHOPIFY_GREEN = "#5e8e3e";
const NVIDIA_GREEN = "#76b900";

/**
 * Onboarding, owner-approved (docs/mockups/onboarding.html, 2026-12-02): our own site, not inside Shopify.
 * Click 1: Connect Shopify. Click 2: Allow in Shopify's pop-up (through Nango). Then the store builds itself on Command
 * and, with the box ticked, Kumo's first 14-day ranges appear without another click.
 */
export default function StartPage() {
  const [shop, setShop] = useState("");
  const [kumo, setKumo] = useState(true);
  const [busy, setBusy] = useState<null | "opening" | "waiting" | "saving">(null);
  const [error, setError] = useState<string | null>(null);

  async function connect() {
    setError(null);
    if (!shop.trim()) return setError("Type your store name first, like your-store.");
    setBusy("opening");
    try {
      const session = await startOnboarding(shop);
      setBusy("waiting");
      const nango = new Nango({ connectSessionToken: session.token });
      // no closed-window detection: it fired while Shopify's window was still open (seen 2026-12-02); "Cancel" resets instead
      const result = await nango.auth("shopify", { params: { subdomain: session.shop } });
      setBusy("saving");
      const { merchant_id } = await completeOnboarding(result.connectionId, kumo);
      window.localStorage.setItem(MERCHANT_KEY, merchant_id);
      // a full page load, so every page reads the new shop
      window.location.href = "/command?welcome=1";
    } catch (e: unknown) {
      setBusy(null);
      const msg = e instanceof Error ? e.message : "";
      if (/closed|cancel/i.test(msg) || (typeof e === "object" && e !== null && "type" in e && /closed|cancel/i.test(String((e as { type: unknown }).type)))) {
        setError("The Shopify window was closed. Click Connect Shopify to try again.");
      } else setError(msg && msg !== "Something went wrong." ? msg : "Could not connect to Shopify. Check the store name and try again.");
    }
  }

  const label = busy === "opening" ? "Opening Shopify…" : busy === "waiting" ? "Waiting for Shopify…" : busy === "saving" ? "Connecting…" : "Connect Shopify →";

  return (
    <div className="relative min-h-screen overflow-hidden bg-[#080812] text-[#e7e7f0]">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute left-1/2 top-[62vh] h-[920px] w-[920px] -translate-x-1/2 rounded-full border border-edge"
        style={{ background: "radial-gradient(circle at 50% 30%,#12122a,#0a0a16 60%)" }}
      />
      <header className="relative z-[1] flex items-center justify-between px-7 py-[18px]">
        <span className="flex items-center gap-2.5 font-semibold">
          <span className="grid h-6 w-6 place-items-center rounded-[7px] border border-edge bg-[#0f0f1a]">
            <i className="block h-3 w-3 rounded-full border-2 border-accent" />
          </span>
          The Terminal
        </span>
      </header>
      <main className="relative z-[1] mx-auto max-w-[640px] px-5 pt-[clamp(30px,10vh,80px)] text-center">
        <h1 className="mb-3 text-[clamp(26px,4.6vw,38px)] font-semibold leading-[1.1] tracking-[-0.02em]">Your next 14 days, per product</h1>
        <p className="mb-6 text-[15.5px] text-[#9a9ab3]">
          Connect your Shopify store and see tested predictions by NVIDIA Kumo on a live 3D globe of your store. No account to create.
        </p>
        <form
          className="flex flex-wrap justify-center gap-2 max-sm:flex-col max-sm:items-stretch"
          onSubmit={(e) => {
            e.preventDefault();
            if (!busy) void connect();
          }}
        >
          <label className="flex min-w-[min(310px,100%)] items-center gap-2.5 rounded-[11px] border border-edge bg-[#0f0f1a] px-3 focus-within:border-accent">
            <Brand name="shopify" bg={SHOPIFY_GREEN} />
            <input
              value={shop}
              onChange={(e) => setShop(e.target.value)}
              placeholder="your-store"
              aria-label="Your Shopify store name"
              spellCheck={false}
              autoFocus
              disabled={busy !== null}
              className="min-w-0 flex-1 bg-transparent py-3 text-[14.5px] outline-none placeholder:text-[#55556d]"
            />
            <em className="not-italic text-[#7a7a93]">.myshopify.com</em>
          </label>
          <button
            type="submit"
            disabled={busy !== null}
            className="inline-flex items-center justify-center gap-2 rounded-[11px] bg-accent px-[18px] py-3 text-[14.5px] font-semibold text-[#0b0b16] hover:bg-[#9aa3fb] disabled:opacity-60"
          >
            {label}
          </button>
        </form>
        {busy === "waiting" && (
          <p className="mt-3 text-[13px] text-muted">
            Finish in the Shopify window: log in and click Allow.{" "}
            <button type="button" onClick={() => setBusy(null)} className="text-accent hover:underline">
              Cancel
            </button>
          </p>
        )}
        {error && <p className="mt-3 text-[13px] text-[#f87171]">{error}</p>}
        <label className="mt-4 inline-flex cursor-pointer items-center gap-2.5 rounded-[10px] border border-edge bg-[#0c0c18] px-3 py-[7px] text-left text-[12.5px] text-[#c9c9d8] max-sm:flex max-sm:items-start">
          <input type="checkbox" checked={kumo} onChange={(e) => setKumo(e.target.checked)} className="h-[15px] w-[15px] accent-[#818cf8]" />
          <Brand name="nvidia" bg={NVIDIA_GREEN} size={18} />
          <span>
            Include predictions by NVIDIA Kumo <span className="text-[#7a7a93]">· sales numbers only, never names or addresses</span>
          </span>
        </label>
        <p className="mt-3 text-xs text-[#7a7a93]">Read-only: we can never change your store · Free during pilot</p>
      </main>
    </div>
  );
}
