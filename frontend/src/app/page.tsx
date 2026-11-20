import { redirect } from "next/navigation";

/** Command has its own address: /command. */
export default function Home() {
  redirect("/command");
}
