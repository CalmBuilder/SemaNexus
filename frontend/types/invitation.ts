// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : invitation.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import type { Role } from '@/enums/auth';
import type { InvitationKind, InvitationStatus } from '@/enums/invitation';

export type Invitation = {
	id: string;
	email: string;
	name: string;
	role: Role;
	kind: InvitationKind;
	status: InvitationStatus;
	expires_at: string;
	created_at: string;
	/** Present only while the invite is active, so the admin can copy the link. */
	url: string | null;
};
