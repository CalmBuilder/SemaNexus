// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : Spinner.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

type SpinnerProps = {
	className?: string;
	'aria-label'?: string;
};

export const Spinner = ({ className = 'h-5 w-5', 'aria-label': label }: SpinnerProps) => (
	<svg
		viewBox="0 0 24 24"
		fill="none"
		stroke="currentColor"
		strokeWidth={1.65}
		strokeLinecap="round"
		strokeLinejoin="round"
		role={label ? 'status' : undefined}
		aria-label={label}
		aria-hidden={label ? undefined : true}
		className={className}
	>
		<circle cx="12" cy="12" r="8.7" opacity="0.25" />
		<path d="m8 13.4 4 2.3 4-2.3M8 10.6l4-2.3 4 2.3-4 2.3-4-2.3Z" />
		<g className="origin-center text-brand motion-safe:animate-spin dark:text-brand-light">
			<path d="M12 3.3a8.7 8.7 0 0 1 8.7 8.7" />
			<circle cx="20.7" cy="12" r="1.5" fill="currentColor" stroke="none" />
		</g>
	</svg>
);

/** A whole-region loader using the SemaNexus mark and the selected accent. */
export const ProductSpinner = ({ className = 'h-12 w-12', ...props }: SpinnerProps) => (
	<Spinner className={className} {...props} />
);
