// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : date.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import dayjs from 'dayjs';
import type { Locale } from '@/i18n/locale';

export type DateInput = string | number | Date;

export const formatDate = (value: DateInput, format = 'MMM DD YYYY'): string =>
	dayjs(value).format(format);

export const formatDateForLocale = (value: DateInput, locale: Locale): string =>
	formatDate(value, locale === 'zh-CN' ? 'YYYY年MM月DD日' : 'MMM DD YYYY');
