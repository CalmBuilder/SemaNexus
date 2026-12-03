// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : imeComposition.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import type { KeyboardEvent } from 'react';

/**
 * True while an input method (Korean, Japanese, Chinese, …) is composing text.
 *
 * Key handlers must ignore these events: the Enter that confirms a composed
 * syllable is otherwise read as submit or commit, sending the message early and
 * leaving the last syllable behind. `keyCode === 229` is a fallback for IMEs
 * that deliver the confirming keydown with `isComposing` already false (Safari
 * with Japanese input, for example).
 */
export function isImeComposing(e: KeyboardEvent): boolean {
	return e.nativeEvent.isComposing || e.keyCode === 229;
}
