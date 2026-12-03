// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : invitation.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

/** Lifecycle of an unused invite link. Accepted invites are deleted. */
export enum InvitationStatus {
	Active = 'active',
	Expired = 'expired',
}

/** Join creates an account; reset updates the password on an existing user. */
export enum InvitationKind {
	Invite = 'invite',
	Reset = 'reset',
}
