// SPDX-License-Identifier: Apache-2.0

import { z } from 'zod';
import type { OpenApiRoute } from '@/types/openapi';

export const openapi: OpenApiRoute = {
	get: {
		path: z.object({ user_id: z.string().min(1) }),
		query: z.object({ v: z.string().optional() }),
		responses: {
			200: {
				description: 'The account photo as a raster image (PNG, JPEG, WebP or GIF).',
				contentType: 'image/*',
				schema: z.string().meta({ format: 'binary' }),
			},
			404: { description: 'No supported photo is stored for this account.' },
		},
	},
};
