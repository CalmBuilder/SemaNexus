// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : BreadcrumbContext.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

'use client';

import {
	createContext,
	useCallback,
	useContext,
	useEffect,
	useMemo,
	useState,
	type ReactNode,
} from 'react';
import { usePathname } from 'next/navigation';
import type { BreadcrumbItem, CrumbIconName } from '@/common/Breadcrumbs';
import { useI18n } from '@/i18n';

const SECTION_LABELS: Record<string, string> = {
	'/chat': 'Chat',
	'/discovery': 'Discovery',
	'/terms': 'Business Glossary',
	'/analysis': 'Analysis',
	'/exploration': 'Exploration',
	'/data': 'All Data',
	'/analytics': 'Analytics',
	'/settings': 'Settings',
	'/account/profile': 'My Profile',
	'/account/api-tokens': 'API Tokens',
};

const SECTION_ICONS: Record<string, CrumbIconName> = {
	'/chat': 'chat',
	'/discovery': 'discovery',
	'/terms': 'glossary',
	'/analysis': 'analysis',
	'/exploration': 'exploration',
	'/data': 'data',
	'/analytics': 'analytics',
	'/settings': 'settings',
	'/account/profile': 'users',
	'/account/api-tokens': 'key',
};

const SETTINGS_SECTION_LABELS: Record<string, string> = {
	connections: 'Connections',
	zones: 'Zones',
	tags: 'Tags',
	rules: 'Rules',
	'semantic-input': 'Semantic Input',
	'file-management': 'File Management',
	profile: 'My Profile',
	users: 'Users',
	groups: 'Groups',
	sso: 'Single Sign-On',
	'import-export': 'Import / Export',
	management: 'Configuration',
	themes: 'Themes',
};

// Each settings page's icon, the same ones its side panel row wears.
const SETTINGS_SECTION_ICONS: Record<string, CrumbIconName> = {
	connections: 'connection',
	zones: 'zone',
	tags: 'tag',
	rules: 'rules',
	'semantic-input': 'semantic-input',
	'file-management': 'file-management',
	profile: 'users',
	users: 'users',
	groups: 'users',
	sso: 'sso',
	'import-export': 'import-export',
	management: 'settings',
	themes: 'theme',
};

const EMPTY_TRAIL: BreadcrumbItem[] = [];

const sectionForPath = (path: string): BreadcrumbItem | null => {
	const href = Object.keys(SECTION_LABELS).find(
		(prefix) => path === prefix || path.startsWith(`${prefix}/`),
	);
	const label = href == null ? undefined : SECTION_LABELS[href];
	return href != null && label != null ? { label, href, icon: SECTION_ICONS[href] } : null;
};

const crumbsForPath = (path: string): BreadcrumbItem[] => {
	const section = sectionForPath(path);
	if (section == null) return EMPTY_TRAIL;
	if (section.href !== '/settings') return [section];

	const slug = path.split('/')[2];
	const label = slug == null ? undefined : SETTINGS_SECTION_LABELS[slug];
	return label == null
		? [section]
		: [section, { label, href: `/settings/${slug}`, icon: SETTINGS_SECTION_ICONS[slug ?? ''] }];
};

const trailKey = (items: BreadcrumbItem[]): string =>
	items
		.map((item) => `${item.label}\u0000${item.href ?? ''}\u0000${item.icon ?? ''}`)
		.join('\u0001');

type BreadcrumbContextValue = {
	previousPath: string | null;
	items: BreadcrumbItem[];
	setTrail: (items: BreadcrumbItem[]) => void;
	rightSlot: ReactNode;
	setRightSlot: (node: ReactNode) => void;
};

const BreadcrumbContext = createContext<BreadcrumbContextValue>({
	previousPath: null,
	items: EMPTY_TRAIL,
	setTrail: () => {},
	rightSlot: null,
	setRightSlot: () => {},
});

export const BreadcrumbProvider = ({ children }: { children: ReactNode }) => {
	const pathname = usePathname();
	const { t } = useI18n();
	const [previousPath, setPreviousPath] = useState<string | null>(null);
	const [currentPath, setCurrentPath] = useState<string | null>(null);
	const [routeCrumbs, setRouteCrumbs] = useState<BreadcrumbItem[]>(EMPTY_TRAIL);
	const [trail, setTrailRaw] = useState<BreadcrumbItem[]>(EMPTY_TRAIL);
	const [rightSlot, setRightSlotRaw] = useState<ReactNode>(null);

	const setRightSlot = useCallback((node: ReactNode) => setRightSlotRaw(node), []);

	const setTrail = useCallback((next: BreadcrumbItem[]) => {
		setTrailRaw((prev) => (trailKey(prev) === trailKey(next) ? prev : next));
	}, []);

	if (pathname !== currentPath) {
		setRouteCrumbs(crumbsForPath(pathname));
		setTrailRaw(EMPTY_TRAIL);
		setPreviousPath(currentPath);
		setCurrentPath(pathname);
	}

	const items = useMemo(
		() => [...routeCrumbs.map((item) => ({ ...item, label: t(item.label) })), ...trail],
		[routeCrumbs, trail, t],
	);

	const value = useMemo(
		() => ({ previousPath, items, setTrail, rightSlot, setRightSlot }),
		[previousPath, items, setTrail, rightSlot, setRightSlot],
	);

	return <BreadcrumbContext.Provider value={value}>{children}</BreadcrumbContext.Provider>;
};

export const useBreadcrumbs = () => useContext(BreadcrumbContext);

export const useBreadcrumbTrail = (items: BreadcrumbItem[]) => {
	const { setTrail } = useBreadcrumbs();

	useEffect(() => {
		setTrail(items);
	});

	useEffect(() => () => setTrail(EMPTY_TRAIL), [setTrail]);
};
