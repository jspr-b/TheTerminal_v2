import { typeColors } from "@/components/shared/BasketGalaxy";
import { selloutVisibility } from "@/components/shared/ProductVisuals";
import type { OverviewProduct, ProductPairs } from "@/lib/api";
import type { WorldPair, WorldProduct } from "./engine";

const NEUTRAL = "#a0a3c4";

/**
 * One mapping from the API to the world, used by the Products page and the product page alike.
 * A real shop can have thousands of products: the 3D world shows the products the pairs endpoint sent
 * (its best sellers); the side list shows the same products. `limited` tells the page to say so.
 */
export function worldData(allProducts: OverviewProduct[], pairs: ProductPairs) {
  const inPairs = new Set(pairs.nodes.map((n) => n.id));
  const limited = pairs.total_products > pairs.nodes.length;
  const products = limited ? allProducts.filter((p) => inPairs.has(p.id)) : allProducts;
  const colors = typeColors(pairs.nodes);
  // best sellers first: most orders in the pairs window (the galaxy draws the top ones big)
  const rankOf = new Map([...pairs.nodes].sort((a, b) => b.orders - a.orders || b.sold - a.sold).map((n, i) => [n.id, i]));
  const showSellout = selloutVisibility(products.map((p) => p.sellout)).shown;
  const index = new Map(products.map((p, i) => [p.id, i]));
  const items: WorldProduct[] = products.map((p) => {
    const f = p.forecast_state !== "too_few_sales" && p.forecast ? { lo: Math.floor(p.forecast.lower), mid: Math.round(p.forecast.value), hi: Math.ceil(p.forecast.upper) } : null;
    const s = showSellout ? p.sellout : null;
    return {
      id: p.id,
      title: p.title,
      type: p.product_type ?? "Other",
      color: (p.product_type && colors.get(p.product_type)) || NEUTRAL,
      stock: p.units,
      f,
      out: s && s.earliest_day !== null ? { e: s.earliest_day, l: s.latest_day } : null,
      band: s ? s.band : null,
      past: p.sales_28d,
      sold14: p.sold_14d,
      rank: rankOf.get(p.id) ?? Number.MAX_SAFE_INTEGER,
    };
  });
  const links: WorldPair[] = pairs.links.flatMap((l) => {
    const a = index.get(l.source);
    const b = index.get(l.target);
    return a === undefined || b === undefined ? [] : [{ a, b, o: l.orders }];
  });
  // `products` lines up with `items` (same index): pass it to anything that uses world positions (side list, filters).
  return { items, links, index, products, limited, shown: products.length, total: pairs.total_products };
}
