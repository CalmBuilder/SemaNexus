// SPDX-License-Identifier: Apache-2.0

import { NextResponse } from 'next/server';
import { withPermission } from '@/auth/with-auth';
import { getPrisma } from '@/lib/prisma';
import {
	readSemanticContentLanguage,
	SEMANTIC_CONTENT_LANGUAGE_KEY as key,
} from '@/lib/semanticContentLanguage';
import { semanticContentLanguageBody } from './openapi';

export const GET = withPermission({ semanticCompilation: ['read'] })(async () => {
	const row = await getPrisma().configuration.findUnique({ where: { key } });
	return NextResponse.json({ language: readSemanticContentLanguage(row?.value) });
});

export const PUT = withPermission({ semanticCompilation: ['manage'] })(async (request) => {
	const parsed = semanticContentLanguageBody.safeParse(await request.json().catch(() => null));
	if (!parsed.success) {
		return NextResponse.json({ error: 'Language must be zh-CN or en.' }, { status: 400 });
	}
	const value = parsed.data.language;
	await getPrisma().configuration.upsert({
		where: { key },
		create: { key, value },
		update: { value },
	});
	return NextResponse.json(parsed.data);
});
