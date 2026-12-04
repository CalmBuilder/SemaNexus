// SPDX-License-Identifier: Apache-2.0

'use client';

import {
	cloneElement,
	isValidElement,
	useId,
	useLayoutEffect,
	useRef,
	useState,
	type ReactNode,
} from 'react';
import { createPortal } from 'react-dom';

type TooltipProps = {
	children: ReactNode;
	slotContent: ReactNode;
	className?: string;
	side?: 'top' | 'bottom';
	align?: 'start' | 'center' | 'end';
};

/** A non-interactive hint that also works when its trigger is reached by keyboard. */
export const Tooltip = ({
	children,
	slotContent,
	className = '',
	side = 'bottom',
	align = 'center',
}: TooltipProps) => {
	const id = useId();
	const anchor = useRef<HTMLSpanElement>(null);
	const floating = useRef<HTMLSpanElement>(null);
	const [position, setPosition] = useState<{ top: number; left: number } | null>(null);
	const show = () => {
		const rect = anchor.current?.getBoundingClientRect();
		if (!rect) return;
		setPosition({
			top: side === 'top' ? rect.top - 8 : rect.bottom + 8,
			left:
				align === 'start'
					? rect.left
					: align === 'end'
						? rect.right
						: rect.left + rect.width / 2,
		});
	};
	useLayoutEffect(() => {
		const element = floating.current;
		if (!position || !element) return;
		const rect = element.getBoundingClientRect();
		const dx =
			rect.left < 8
				? 8 - rect.left
				: rect.right > window.innerWidth - 8
					? window.innerWidth - 8 - rect.right
					: 0;
		const dy =
			rect.top < 8
				? 8 - rect.top
				: rect.bottom > window.innerHeight - 8
					? window.innerHeight - 8 - rect.bottom
					: 0;
		element.style.translate = `${dx}px ${dy}px`;
	}, [position]);
	const child = isValidElement<{ 'aria-describedby'?: string }>(children)
		? cloneElement(children, {
				'aria-describedby':
					[children.props['aria-describedby'], position && id]
						.filter(Boolean)
						.join(' ') || undefined,
			})
		: children;
	return (
		<span
			ref={anchor}
			className="inline-flex"
			onMouseEnter={show}
			onMouseLeave={() => setPosition(null)}
			onFocus={show}
			onBlur={(event) => {
				if (!event.currentTarget.contains(event.relatedTarget)) setPosition(null);
			}}
		>
			{child}
			{position &&
				createPortal(
					<span
						ref={floating}
						id={id}
						role="tooltip"
						className={`pointer-events-none fixed ${className}`}
						style={{
							top: position.top,
							left: position.left,
							transform: `translate(${align === 'start' ? '0' : align === 'end' ? '-100%' : '-50%'}, ${side === 'top' ? '-100%' : '0'})`,
						}}
					>
						{slotContent}
					</span>,
					document.body,
				)}
		</span>
	);
};
