export type RoleType = "ADMIN" | "ECM" | "BUYER_REP" | "PROPOSER" | "IO" | "IE";

export const BUYER_SIDE_ROLES: RoleType[] = ["ADMIN", "ECM", "BUYER_REP", "IO", "IE"];

export interface User {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  title?: string | null;
  role_type: RoleType;
  status: string;
  company_id?: string | null;
  mfa_enabled: boolean;
}

export interface RFPEvent {
  id: string;
  event_number: string;
  title: string;
  description?: string | null;
  bid_format: string;
  status: string;
  effective_status?: string;
  bids_sealed?: boolean;
  pre_bid_enabled: boolean;
  event_open_datetime?: string | null;
  event_close_datetime?: string | null;
  accept_late_submissions: boolean;
  docket_number?: string | null;
  island: string;
  round_number: number;
  parent_event_id?: string | null;
  created_at: string;
}

export interface Participant {
  id: string;
  user_id: string;
  participant_role: string;
  approval_status: string;
  bid_intention?: string | null;
  team_name?: string | null;
  user?: User | null;
}

export interface DocumentItem {
  id: string;
  document_category: string;
  document_type: string;
  file_name: string;
  file_size_bytes: number;
  reference_id?: string | null;
  description?: string | null;
  upload_timestamp: string;
  is_late: boolean;
  phase: string;
  team_name?: string | null;
  checksum_sha256?: string | null;
}

export interface SealedTeamSummary {
  team_name: string;
  file_count: number;
  last_upload_timestamp?: string | null;
}

export interface ActivityLogItem {
  id: string;
  action: string;
  actor_id?: string | null;
  actor_name?: string | null;
  target_type?: string | null;
  target_id?: string | null;
  activity_metadata: Record<string, unknown>;
  ip_address?: string | null;
  timestamp: string;
}
