import HistorySvg from './svg/history.svg';
import CheckCircleSvg from './svg/check-circle.svg';
import PdfSvg from './svg/pdf.svg';
import ArrowRightFullSvg from './svg/arrow-right-full.svg';
import SidePanelSvg from './svg/side-panel.svg';
import SidePanelOffSvg from './svg/side-panel-off.svg';
import OdbcSvg from './svg/odbc.svg';
import LocalUndoSvg from './svg/undo.svg';
import LocalRedoSvg from './svg/redo.svg';
import LocalMinimizeViewSvg from './svg/minimize-view.svg';
import LocalLastUsedSvg from './svg/last-used.svg';
import LocalExpandSvg from './svg/expand.svg';
import LocalBiElementsSvg from './svg/bi-elements.svg';
// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : Icon.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import type { FC, SVGProps } from 'react';

import ClientIdSvg from './svg/client-id.svg';
import UrlSvg from './svg/url.svg';
import MenuSvg from './svg/menu.svg';
import DotsVerticalSvg from './svg/dots-vertical.svg';
import PencilSvg from './svg/pencil.svg';
import TrashSvg from './svg/trash.svg';
import SendSvg from './svg/send.svg';
import StopSvg from './svg/stop.svg';
import CheckSvg from './svg/check.svg';
import CopySvg from './svg/copy.svg';
import ChatBubbleSvg from './svg/chat-bubble.svg';
import ChevronDownSvg from './svg/chevron-down.svg';
import ChevronRightSvg from './svg/chevron-right.svg';
import DatabaseSvg from './svg/database.svg';
import SettingsSvg from './svg/settings.svg';
import ChartBarSvg from './svg/chart-bar.svg';
import TableSvg from './svg/table.svg';
import ViewSvg from './svg/view.svg';
import MaterializedViewSvg from './svg/materialized-view.svg';
import SchemaSvg from './svg/schema.svg';
import ColumnSvg from './svg/column.svg';
import ChartLineSvg from './svg/chart-line.svg';
import UsersSvg from './svg/users.svg';
import ThemeSvg from './svg/theme.svg';
import UserSvg from './svg/user.svg';
import UserRoleSvg from './svg/user-role.svg';
import EnvelopeSvg from './svg/envelope.svg';
import KeySvg from './svg/key.svg';
import TagSvg from './svg/tag.svg';
import TermsSvg from './svg/terms.svg';
import ExplorationSvg from './svg/exploration.svg';
import LinkSvg from './svg/link.svg';
import ExternalLinkSvg from './svg/external-link.svg';
import ConnectionSvg from './svg/connection.svg';
import CertificationSvg from './svg/certification.svg';
import CloseSvg from './svg/close.svg';
import PlusSvg from './svg/plus.svg';
import DownloadSvg from './svg/download.svg';
import UploadSvg from './svg/upload.svg';
import FileSvg from './svg/file.svg';
import CodeBracketSvg from './svg/code-bracket.svg';
import LightningSvg from './svg/lightning.svg';
import DiscoverySvg from './svg/discovery.svg';
import FilterSvg from './svg/filter.svg';
import FilterFilledSvg from './svg/filter-filled.svg';
import FiltersSvg from './svg/filters.svg';
import SnowflakeSvg from './svg/snowflake.svg';
import ViewCardSvg from './svg/view-card.svg';
import ViewListSvg from './svg/view-list.svg';
import DateSvg from './svg/date.svg';
import BirthdaySvg from './svg/birthday.svg';
import SaveSvg from './svg/save.svg';
import TypeIntegerSvg from './svg/type-integer.svg';
import TypeDecimalSvg from './svg/type-decimal.svg';
import TypeStringSvg from './svg/type-string.svg';
import TypeBooleanSvg from './svg/type-boolean.svg';
import TypeBinarySvg from './svg/type-binary.svg';
import TypeGeospatialSvg from './svg/type-geospatial.svg';
import TypeSemiStructuredSvg from './svg/type-semi-structured.svg';
import TypeOtherSvg from './svg/type-other.svg';
import DescriptionSvg from './svg/description.svg';
import SortSvg from './svg/sort.svg';
import CloseXSmallSvg from './svg/close-x-small.svg';
import AddPlusSvg from './svg/add-plus.svg';
import AddPlusSmallSvg from './svg/add-plus-small.svg';
import GoToLinkSvg from './svg/go-to-link.svg';
import ArrowDownFullSvg from './svg/arrow-down-full.svg';
import SortDescendingSvg from './svg/sort-descending.svg';
import CheckedSvg from './svg/checked.svg';
import InfoSvg from './svg/info.svg';
import SampleValuesSvg from './svg/sample-values.svg';
import CertificationMarkSvg from './svg/certification-mark.svg';
import EditSvg from './svg/edit.svg';
import ExcelSvg from './svg/excel.svg';
import SearchSvg from './svg/search.svg';
import CloseXSvg from './svg/close-x.svg';
import ZoneSvg from './svg/zone.svg';
import AttributesSvg from './svg/attributes.svg';
import CollapseLeftSvg from './svg/collapse-left.svg';
import CollapseRightSvg from './svg/collapse-right.svg';
import SemanticFabricSvg from './svg/semantic-fabric.svg';
import AccessSvg from './svg/access.svg';
import SystemMetricSvg from './svg/system-metric.svg';
import SystemAnalysisSvg from './svg/system-analysis.svg';
import SystemQuerySvg from './svg/system-query.svg';

export enum IconName {
	SidePanelOff = 'side-panel-off',
	SidePanel = 'side-panel',
	ArrowRightFull = 'arrow-right-full',
	Pdf = 'pdf',
	CheckCircle = 'check-circle',
	History = 'history',
	Odbc = 'odbc',
	Undo = 'local-undo',
	StatusSuccess = 'local-statussuccess',
	StatusError = 'local-statuserror',
	RelationshipView = 'local-relationshipview',
	Refresh = 'local-refresh',
	Redo = 'local-redo',
	RadioUncheckedDisabled = 'local-radiouncheckeddisabled',
	RadioUnchecked = 'local-radiounchecked',
	RadioCheckedDisabled = 'local-radiocheckeddisabled',
	RadioChecked = 'local-radiochecked',
	MinimizeView = 'local-minimizeview',
	MaximizeView = 'local-maximizeview',
	LastUsed = 'local-lastused',
	GridDots = 'local-griddots',
	ExpandDiagonal = 'local-expanddiagonal',
	Expand = 'local-expand',
	DataObjects = 'local-dataobjects',
	CollapseDiagonal = 'local-collapsediagonal',
	ChevronLeft = 'local-chevronleft',
	ChevronDoubleLeft = 'local-chevrondoubleleft',
	BiElements = 'local-bielements',
	Analyses = 'local-analyses',
	Alias = 'local-alias',
	Close = 'close',
	Plus = 'plus',
	Menu = 'menu',
	DotsVertical = 'dots-vertical',
	Pencil = 'pencil',
	Trash = 'trash',
	Send = 'send',
	Stop = 'stop',
	Check = 'check',
	Copy = 'copy',
	ChatBubble = 'chat-bubble',
	ChevronDown = 'chevron-down',
	ChevronRight = 'chevron-right',
	Database = 'database',
	Settings = 'settings',
	ChartBar = 'chart-bar',
	ChartLine = 'chart-line',
	Table = 'table',
	View = 'view',
	MaterializedView = 'materialized-view',
	Schema = 'schema',
	Column = 'column',
	Users = 'users',
	Theme = 'theme',
	User = 'user',
	UserRole = 'user-role',
	/** An envelope, for sending something by email. */
	Envelope = 'envelope',
	Key = 'key',
	Tag = 'tag',
	Terms = 'terms',
	Exploration = 'exploration',
	Link = 'link',
	ExternalLink = 'external-link',
	Connection = 'connection',
	Certification = 'certification',
	Download = 'download',
	Upload = 'upload',
	File = 'file',
	CodeBracket = 'code-bracket',
	Lightning = 'lightning',
	Discovery = 'discovery',
	Filter = 'filter',
	FilterFilled = 'filter-filled',
	/** The design's "System / Filters": three sliders, ahead of the Advanced Search link. */
	Filters = 'filters',
	Snowflake = 'snowflake',
	ViewCard = 'view-card',
	ViewList = 'view-list',
	Date = 'date',
	/** A birthday cake, for a date of birth. */
	Birthday = 'birthday',
	/** A floppy disk, for saving. */
	Save = 'save',
	/** The design system's data type icons, one per kind of column type. */
	TypeInteger = 'type-integer',
	TypeDecimal = 'type-decimal',
	TypeString = 'type-string',
	TypeBoolean = 'type-boolean',
	TypeBinary = 'type-binary',
	TypeGeospatial = 'type-geospatial',
	TypeSemiStructured = 'type-semi-structured',
	TypeOther = 'type-other',
	/** The design system's "Sort Ascending" and "Checked Vi" (a menu's selected mark). */
	/** The design system's filled "Arrows / Down Full", the mark on a select. */
	ArrowDownFull = 'arrow-down-full',
	/** The design system's "Plus +" and "Go To, Link". */
	AddPlus = 'add-plus',
	AddPlusSmall = 'add-plus-small',
	GoToLink = 'go-to-link',
	/** The design system's "Close X small", the mark on a removable tag. */
	CloseXSmall = 'close-x-small',
	Sort = 'sort',
	SortDescending = 'sort-descending',
	Checked = 'checked',
	Description = 'description',
	Info = 'info',
	SampleValues = 'sample-values',
	/** The design system's "SemaNexus System / Certification": a card's title icon. */
	CertificationMark = 'certification-mark',
	Edit = 'edit',
	Excel = 'excel',
	Search = 'search',
	CloseX = 'close-x',
	/** The design system's "SemaNexus System / Zone" and "SemaNexus System / Attributes". */
	Zone = 'zone',
	Attributes = 'attributes',
	/** The design system's "Collapse Left/Right", "Maximize View" and the coloured "Status" marks. */
	CollapseLeft = 'collapse-left',
	CollapseRight = 'collapse-right',
	/** The design system's settings navigation icons. */
	SemanticFabric = 'semantic-fabric',
	Access = 'access',
	ClientId = 'client-id',
	Url = 'url',
	/** The design system's "SemaNexus Checkbox" states. */
	/** The design system's "SemaNexus Radio Button" states. */
	/** The design system's "SemaNexus Toggle" states. */
	SystemMetric = 'system-metric',
	SystemAnalysis = 'system-analysis',
	SystemQuery = 'system-query',
}

const StrokeIcon = (props: SVGProps<SVGSVGElement>) => (
	<svg
		viewBox="0 0 24 24"
		fill="none"
		stroke="currentColor"
		strokeWidth={1.5}
		strokeLinecap="round"
		strokeLinejoin="round"
		{...props}
	/>
);

const radioIcon = (checked: boolean, disabled: boolean): FC<SVGProps<SVGSVGElement>> =>
	function RadioIcon(props) {
		return (
			<svg viewBox="0 0 24 24" fill="none" {...props}>
				<g
					opacity={disabled ? 0.4 : 1}
					className={checked && !disabled ? 'text-action' : undefined}
				>
					<circle cx="12" cy="12" r="6" stroke="currentColor" strokeWidth="1.5" />
					{checked && <circle cx="12" cy="12" r="3.5" fill="currentColor" />}
				</g>
			</svg>
		);
	};

const icons: Record<IconName, FC<SVGProps<SVGSVGElement>>> = {
	[IconName.SidePanelOff]: SidePanelOffSvg,
	[IconName.SidePanel]: SidePanelSvg,
	[IconName.ArrowRightFull]: ArrowRightFullSvg,
	[IconName.Pdf]: PdfSvg,
	[IconName.CheckCircle]: CheckCircleSvg,
	[IconName.History]: HistorySvg,
	[IconName.Odbc]: OdbcSvg,
	[IconName.Undo]: LocalUndoSvg,
	[IconName.StatusSuccess]: CheckSvg,
	[IconName.StatusError]: (props) => (
		<StrokeIcon {...props}>
			<circle cx="12" cy="12" r="8" />
			<path d="m9 9 6 6m0-6-6 6" />
		</StrokeIcon>
	),
	[IconName.RelationshipView]: ConnectionSvg,
	[IconName.Refresh]: (props) => (
		<StrokeIcon {...props}>
			<path d="M20 5v6h-6M4 19v-6h6M20 11a8 8 0 0 0-14-4m-2 6a8 8 0 0 0 14 4" />
		</StrokeIcon>
	),
	[IconName.Redo]: LocalRedoSvg,
	[IconName.RadioUncheckedDisabled]: radioIcon(false, true),
	[IconName.RadioUnchecked]: radioIcon(false, false),
	[IconName.RadioCheckedDisabled]: radioIcon(true, true),
	[IconName.RadioChecked]: radioIcon(true, false),
	[IconName.MinimizeView]: LocalMinimizeViewSvg,
	[IconName.MaximizeView]: (props) => (
		<StrokeIcon {...props}>
			<path d="M5 9V5h4m6 0h4v4m0 6v4h-4M9 19H5v-4M5 5l5 5m4 4 5 5M5 19l5-5m4-4 5-5" />
		</StrokeIcon>
	),
	[IconName.LastUsed]: LocalLastUsedSvg,
	[IconName.GridDots]: (props) => (
		<StrokeIcon {...props}>
			<g fill="currentColor" stroke="none">
				<circle cx="6" cy="6" r="1.25" />
				<circle cx="6" cy="12" r="1.25" />
				<circle cx="6" cy="18" r="1.25" />
				<circle cx="12" cy="6" r="1.25" />
				<circle cx="12" cy="12" r="1.25" />
				<circle cx="12" cy="18" r="1.25" />
				<circle cx="18" cy="6" r="1.25" />
				<circle cx="18" cy="12" r="1.25" />
				<circle cx="18" cy="18" r="1.25" />
			</g>
		</StrokeIcon>
	),
	[IconName.ExpandDiagonal]: (props) => (
		<StrokeIcon {...props}>
			<path d="M5 14v5h5m-5 0 14-14m-5 0h5v5" />
		</StrokeIcon>
	),
	[IconName.Expand]: LocalExpandSvg,
	[IconName.DataObjects]: DatabaseSvg,
	[IconName.CollapseDiagonal]: (props) => (
		<StrokeIcon {...props}>
			<path d="M5 14h5v5m0-5-5 5M19 10h-5V5m0 5 5-5" />
		</StrokeIcon>
	),
	[IconName.ChevronLeft]: (props) => (
		<StrokeIcon {...props}>
			<path d="m15 6-6 6 6 6" />
		</StrokeIcon>
	),
	[IconName.ChevronDoubleLeft]: (props) => (
		<StrokeIcon {...props}>
			<path d="m12 6-6 6 6 6m6-12-6 6 6 6" />
		</StrokeIcon>
	),
	[IconName.BiElements]: LocalBiElementsSvg,
	[IconName.Analyses]: ChartBarSvg,
	[IconName.Alias]: LinkSvg,
	[IconName.ClientId]: ClientIdSvg,
	[IconName.Url]: UrlSvg,
	[IconName.Close]: CloseSvg,
	[IconName.Plus]: PlusSvg,
	[IconName.Menu]: MenuSvg,
	[IconName.DotsVertical]: DotsVerticalSvg,
	[IconName.Pencil]: PencilSvg,
	[IconName.Trash]: TrashSvg,
	[IconName.Send]: SendSvg,
	[IconName.Stop]: StopSvg,
	[IconName.Check]: CheckSvg,
	[IconName.Copy]: CopySvg,
	[IconName.ChatBubble]: ChatBubbleSvg,
	[IconName.ChevronDown]: ChevronDownSvg,
	[IconName.ChevronRight]: ChevronRightSvg,
	[IconName.Database]: DatabaseSvg,
	[IconName.Settings]: SettingsSvg,
	[IconName.ChartBar]: ChartBarSvg,
	[IconName.ChartLine]: ChartLineSvg,
	[IconName.Table]: TableSvg,
	[IconName.View]: ViewSvg,
	[IconName.MaterializedView]: MaterializedViewSvg,
	[IconName.Schema]: SchemaSvg,
	[IconName.Column]: ColumnSvg,
	[IconName.Users]: UsersSvg,
	[IconName.Theme]: ThemeSvg,
	[IconName.User]: UserSvg,
	[IconName.UserRole]: UserRoleSvg,
	[IconName.Envelope]: EnvelopeSvg,
	[IconName.Key]: KeySvg,
	[IconName.Tag]: TagSvg,
	[IconName.Terms]: TermsSvg,
	[IconName.Exploration]: ExplorationSvg,
	[IconName.Link]: LinkSvg,
	[IconName.ExternalLink]: ExternalLinkSvg,
	[IconName.Connection]: ConnectionSvg,
	[IconName.Certification]: CertificationSvg,
	[IconName.Download]: DownloadSvg,
	[IconName.Upload]: UploadSvg,
	[IconName.File]: FileSvg,
	[IconName.CodeBracket]: CodeBracketSvg,
	[IconName.Lightning]: LightningSvg,
	[IconName.Discovery]: DiscoverySvg,
	[IconName.Filter]: FilterSvg,
	[IconName.FilterFilled]: FilterFilledSvg,
	[IconName.Filters]: FiltersSvg,
	[IconName.Snowflake]: SnowflakeSvg,
	[IconName.ViewCard]: ViewCardSvg,
	[IconName.ViewList]: ViewListSvg,
	[IconName.Date]: DateSvg,
	[IconName.Birthday]: BirthdaySvg,
	[IconName.Save]: SaveSvg,
	[IconName.TypeInteger]: TypeIntegerSvg,
	[IconName.TypeDecimal]: TypeDecimalSvg,
	[IconName.TypeString]: TypeStringSvg,
	[IconName.TypeBoolean]: TypeBooleanSvg,
	[IconName.TypeBinary]: TypeBinarySvg,
	[IconName.TypeGeospatial]: TypeGeospatialSvg,
	[IconName.TypeSemiStructured]: TypeSemiStructuredSvg,
	[IconName.TypeOther]: TypeOtherSvg,
	[IconName.ArrowDownFull]: ArrowDownFullSvg,
	[IconName.AddPlus]: AddPlusSvg,
	[IconName.AddPlusSmall]: AddPlusSmallSvg,
	[IconName.GoToLink]: GoToLinkSvg,
	[IconName.CloseXSmall]: CloseXSmallSvg,
	[IconName.Sort]: SortSvg,
	[IconName.SortDescending]: SortDescendingSvg,
	[IconName.Checked]: CheckedSvg,
	[IconName.Description]: DescriptionSvg,
	[IconName.Info]: InfoSvg,
	[IconName.SampleValues]: SampleValuesSvg,
	[IconName.CertificationMark]: CertificationMarkSvg,
	[IconName.Edit]: EditSvg,
	[IconName.Excel]: ExcelSvg,
	[IconName.Search]: SearchSvg,
	[IconName.CloseX]: CloseXSvg,
	[IconName.Zone]: ZoneSvg,
	[IconName.Attributes]: AttributesSvg,
	[IconName.CollapseLeft]: CollapseLeftSvg,
	[IconName.CollapseRight]: CollapseRightSvg,
	[IconName.SemanticFabric]: SemanticFabricSvg,
	[IconName.Access]: AccessSvg,
	[IconName.SystemMetric]: SystemMetricSvg,
	[IconName.SystemAnalysis]: SystemAnalysisSvg,
	[IconName.SystemQuery]: SystemQuerySvg,
};

export type IconProps = SVGProps<SVGSVGElement> & {
	name: IconName;
};

export const Icon: FC<IconProps> = ({ name, ...props }) => {
	const SvgComponent = icons[name];
	return <SvgComponent {...props} />;
};
