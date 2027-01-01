// SPDX-License-Identifier: Apache-2.0

export type MarkdownChunk =
	| {
			kind: 'text';
			start: number;
			text: string;
			startsMidLine: boolean;
			endsMidLine: boolean;
	  }
	| { kind: 'code'; text: string; inner: string };
