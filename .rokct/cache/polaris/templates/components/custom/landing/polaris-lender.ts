/*
 * Copyright (c) 2026 ROKCT INTELLIGENCE (PTY) LTD
 *
 * This program is free software: you can redistribute it and/or modify
 * it under the terms of the GNU Affero General Public License as published
 * by the Free Software Foundation, version 3.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
 * GNU Affero General Public License for more details.
 *
 * You should have received a copy of the GNU Affero General Public License
 * along with this program. If not, see <https://www.gnu.org/licenses/>.
 */

// Whether this site may offer credit at all (1.17.0). The National Credit
// Act, section 76(3): somebody who must be registered as a credit provider
// and isn't may not advertise that credit is available. Section 52(5): a
// registered one names itself and its number on all its papers. So there is
// one switch and it is the registration itself: the company that holds it
// and its NCR number, set by the shell in next.config.mjs `env`. With either
// missing, or a number that isn't one, the site says it isn't open: no
// price, no example, no way to apply, sign up or download. Never fill in a
// number that the National Credit Regulator has not given to that company.
//
// Import-free, so server modules, client ones and a plain node test share it.

export interface PolarisLender {
  /** The registered company, as the certificate has it. */
  company: string;
  /** Its number, "NCRCP" and digits. */
  ncr: string;
}

const NCR_NUMBER = /^NCRCP\d{1,8}$/;

/** The registered lender behind the site, or null: not open. */
export function polarisLender(
  company: string | undefined = process.env.NEXT_PUBLIC_LENDER_COMPANY,
  ncr: string | undefined = process.env.NEXT_PUBLIC_LENDER_NCR,
): PolarisLender | null {
  const name = (company ?? "").trim();
  const number = (ncr ?? "").replace(/\s+/g, "").toUpperCase();
  return name && NCR_NUMBER.test(number) ? { company: name, ncr: number } : null;
}

export const POLARIS_LENDER = polarisLender();

/** Whether the site may show and take part in lending. */
export const POLARIS_OPEN = POLARIS_LENDER !== null;

/** What the site says while it isn't open. Nothing here speaks of credit, a price or a date. */
export const POLARIS_CLOSED = {
  headline: { lead: "Polaris isn't", accent: "open", tail: "yet." },
  lede: "You can't apply for anything here at the moment. If somebody asks you for money in our name, don't pay: it isn't us.",
  signIn: "Sign in",
  about: "About Polaris",
  metadata: {
    title: "Polaris isn't open yet",
    tagline: "Not open yet",
    description: "Polaris isn't open yet. You can't apply for anything here at the moment.",
  },
} as const;
