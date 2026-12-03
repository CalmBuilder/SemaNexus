// SPDX-License-Identifier: Apache-2.0

export const API_TOKEN_PREFIX = 'semanexus_';

export const isApiToken = (token: string): boolean => token.startsWith(API_TOKEN_PREFIX);
