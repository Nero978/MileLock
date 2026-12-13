import { h } from 'vue'
import {
  CheckCircleIcon,
  EditIcon,
  ErrorCircleIcon,
  FileAddIcon,
  FileExportIcon,
  FileSearchIcon,
  RollbackIcon,
  SealIcon,
  TimeIcon,
  WalletIcon,
} from 'tdesign-icons-vue-next'

const eventStyles = {
  ProjectCreated: ['primary', FileAddIcon],
  ProjectAccepted: ['success', CheckCircleIcon],
  TermsRecorded: ['primary', FileAddIcon],
  Funded: ['success', WalletIcon],
  Delivered: ['primary', FileExportIcon],
  ReworkRequested: ['warning', RollbackIcon],
  Settled: ['success', WalletIcon],
  Expired: ['default', TimeIcon],
  Proposed: ['warning', EditIcon],
  ApprovalSet: ['warning', EditIcon],
  Applied: ['success', CheckCircleIcon],
  DisputeOpened: ['danger', ErrorCircleIcon],
  EvidenceSubmitted: ['warning', FileSearchIcon],
  RulingIssued: ['danger', SealIcon],
}

const colors = {
  primary: 'var(--td-brand-color)',
  success: 'var(--td-success-color)',
  warning: 'var(--td-warning-color)',
  danger: 'var(--td-error-color)',
  default: 'var(--td-text-color-secondary)',
}

export function timelineEvent(kind) {
  const [theme, icon] = eventStyles[kind] ?? ['primary', FileAddIcon]
  return {
    theme,
    dot: () => h(icon, { size: '18px', style: { color: colors[theme] }, 'aria-hidden': 'true' }),
  }
}
