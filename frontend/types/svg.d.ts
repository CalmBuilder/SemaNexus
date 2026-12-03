// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : svg.d.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

declare module '*.svg' {
	import type { FC, SVGProps } from 'react';
	const component: FC<SVGProps<SVGSVGElement>>;
	export default component;
}
