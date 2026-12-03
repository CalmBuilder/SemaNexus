// @Time    : 2026/12/02 11:57
// @Author  : zhanglp8181
// @File    : server.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import 'server-only';
import { cookies } from 'next/headers';
import { LOCALE_COOKIE, resolveLocale, type Locale } from './locale';

export const getServerLocale = async (): Promise<Locale> =>
	resolveLocale((await cookies()).get(LOCALE_COOKIE)?.value);
