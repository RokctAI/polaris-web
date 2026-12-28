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

// Whether the borrower pages take an application (1.17.0): only when the
// server says that the lender is licensed, and on a lender's own site only
// when that site names the lender and its number too
// (components/custom/landing/polaris-lender.ts). No answer from the server
// is a no. The server refuses an application without a licence itself.

export function mayApply(licence: { licensed?: boolean } | null | undefined): boolean {
  const ownSite = process.env.NEXT_PUBLIC_LENDER_SITE === "1";
  const named = !!process.env.NEXT_PUBLIC_LENDER_COMPANY && !!process.env.NEXT_PUBLIC_LENDER_NCR;
  return licence?.licensed === true && (!ownSite || named);
}
