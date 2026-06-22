export type NotificationName =
  | "share_feedback"
  | "acknowledgement"
  | "new_ticket_to_agent"
  | "assignment_to_agent"
  | "ticket_update"
  | "reply_to_agents"
  | "reply_via_agent";

export type Notification = {
  name: NotificationName;
  label: string;
  description: string;
};

export type AtLeastOneNotifcation = [Notification, ...Notification[]];

export type BaseSettings = {
  enabled: boolean;
  content: string;
};
