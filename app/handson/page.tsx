/**
 * Where the sign-in sends people (auth_sdk's middleware: / goes to /handson).
 * Without this page logging in ended in "page not found" (agent queue item 664).
 *
 * The same as this site's own / (polaris_sdk's app/page.tsx): lending staff to
 * the back office, everybody else to their loans.
 */
import { redirect } from "next/navigation";

import { AccessService } from "@/app/services/all/lending/access";

export const dynamic = "force-dynamic";

export default async function SignedInHome() {
  const access = await AccessService.get();
  redirect(access?.is_staff ? "/handson/all/lending" : "/loans");
}
