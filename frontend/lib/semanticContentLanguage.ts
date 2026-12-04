// SPDX-License-Identifier: Apache-2.0

import type { SemanticContentLanguage } from '@/types/semanticContentLanguage';

export const SEMANTIC_CONTENT_LANGUAGE_KEY = 'semantic_content_language';
export const SEMANTIC_CONTENT_LANGUAGES = ['zh-CN', 'en'] as const;

export const readSemanticContentLanguage = (value?: string): SemanticContentLanguage =>
	value === 'en' ? 'en' : 'zh-CN';
