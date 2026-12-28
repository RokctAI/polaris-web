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

// Polaris's answer for auth_sdk's register registry (1.17.0): no new
// accounts while the site isn't open (landing/polaris-lender.ts), so
// /register goes to the sign-in. Once open, auth_sdk's own page, unchanged.

import type { RegisterConfig } from "@/components/custom/auth/register-registry";
import { POLARIS_OPEN } from "@/components/custom/landing/polaris-lender";

const POLARIS_REGISTER: RegisterConfig = { enabled: POLARIS_OPEN };

export default POLARIS_REGISTER;
