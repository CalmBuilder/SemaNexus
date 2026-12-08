// SPDX-License-Identifier: Apache-2.0

import { Tooltip } from '@/common/Tooltip';
import { Icon, IconName } from '@/common/icons';

export const InfoHint = ({ hint }: { hint: string }) => (
	<Tooltip slotContent={hint}>
		<button
			type="button"
			aria-label={hint}
			className="flex size-5 items-center justify-center text-secondary"
		>
			<Icon name={IconName.Info} className="h-4 w-4" aria-hidden />
		</button>
	</Tooltip>
);
