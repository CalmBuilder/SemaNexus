// SPDX-License-Identifier: Apache-2.0

'use client';

import { useRef, useEffect, type InputHTMLAttributes } from 'react';

type CheckboxProps = Omit<InputHTMLAttributes<HTMLInputElement>, 'type' | 'onChange'> & {
	indeterminate?: boolean;
	onChange?: (checked: boolean) => void;
};

/** A native checkbox keeps keyboard and screen-reader behaviour in the browser. */
export const Checkbox = ({
	indeterminate = false,
	onChange,
	className = '',
	...props
}: CheckboxProps) => {
	const ref = useRef<HTMLInputElement>(null);
	useEffect(() => {
		if (ref.current) ref.current.indeterminate = indeterminate;
	}, [indeterminate]);
	return (
		<input
			{...props}
			ref={ref}
			type="checkbox"
			onChange={(event) => onChange?.(event.target.checked)}
			className={`h-4 w-4 shrink-0 rounded border-zinc-300 accent-brand focus-visible:outline-2 focus-visible:outline-brand disabled:cursor-default ${className}`}
		/>
	);
};
