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


// Formatting and wording shared by the borrower pages under /loans.

import { storedMoment } from "@/app/lib/stored-time";

export function money(value: number | null | undefined, currency?: string | null) {
  const amount = Number(value ?? 0);
  try {
    return new Intl.NumberFormat("en-ZA", {
      style: "currency",
      currency: currency || "ZAR",
    }).format(amount);
  } catch {
    return `${currency ?? ""} ${amount.toFixed(2)}`.trim();
  }
}

export function day(value: string | null | undefined) {
  if (!value) return "—";
  const date = storedMoment(value);
  if (Number.isNaN(date.getTime())) return value.slice(0, 10);
  return new Intl.DateTimeFormat("en-ZA", { dateStyle: "medium" }).format(date);
}

/** What an application's status means to the borrower. */
export const STATUS_WORDS: Record<string, { label: string; tone: "neutral" | "good" | "bad" | "wait" ; line: string }> = {
  Draft: {
    label: "Not sent yet",
    tone: "neutral",
    line: "You started this application but have not sent it.",
  },
  Submitted: {
    label: "With us",
    tone: "wait",
    line: "We have your application and are checking it. Upload any missing documents below.",
  },
  Approved: {
    label: "Approved",
    tone: "good",
    line: "Your loan is approved. Read the contract below and accept or decline it.",
  },
  Rejected: {
    label: "Not approved",
    tone: "bad",
    line: "We could not approve this application.",
  },
  Disbursed: {
    label: "Paid out",
    tone: "good",
    line: "We paid the loan into your bank account.",
  },
  Cancelled: {
    label: "Cancelled",
    tone: "neutral",
    line: "This application was cancelled.",
  },
};

/** An accepted loan that is not paid yet: the borrower waits; the lender pays and marks it paid (Ray 2026-12-20). */
export const BEING_PAID_LINE = "You accepted the contract. We are paying the loan into your bank account, and this page shows it as paid out once it is in.";

/** The line under the amount on /loans/[id]: the status line, or the being-paid line for an accepted Approved loan. */
export function borrowerLine(status: string | null | undefined, contractStatus: string | null | undefined) {
  if (status === "Approved" && contractStatus === "Accepted") return BEING_PAID_LINE;
  return statusWords(status).line;
}

export function statusWords(status: string | null | undefined) {
  return (
    STATUS_WORDS[status ?? ""] ?? {
      label: status || "Unknown",
      tone: "neutral" as const,
      line: "",
    }
  );
}
