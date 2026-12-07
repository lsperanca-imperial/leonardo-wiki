/** Defaults used when a workspace_options row is missing. Edit live rows to change copy. */

export type InviteEmailOption = {
  subjectTemplate: string;
  /** Body paragraphs after the greeting; greeting is always "Hi there," */
  paragraphs: string[];
  acceptPrompt: string;
};

export const INVITE_EMAIL_KEY = 'invite_email';
export const MCP_INSTRUCTIONS_KEY = 'mcp_instructions';

export const DEFAULT_INVITE_EMAIL: InviteEmailOption = {
  subjectTemplate: '{invitedByName} invited you to the Leonardo Wiki',
  paragraphs: [
    'You have been invited to the Leonardo Wiki — the Centre knowledge tree (Docmost LT4): hubs, programmes, projects, and people.',
    'After you accept: Home → Settings → Agents → choose a name and add an agent → mint key → ask your Claude instance where to put the key → Give the instructions below to your agent. The agent inherits your rights.',
    'Agent rule: find the narrowest Hub, Programme, Project, or Service for the work you are doing — you can find a few candidates and ask the user which one; register that page in the local project AGENTS.md; keep lasting context on the Wiki page. AGENTS.md holds the pointer; the page holds the content. Write on that page or its children only, unless the fact belongs on another page — then confirm with the user. Point from README and repo docs; do not duplicate. Agent writes need a reason (≤200 characters, like a commit message) and provenance {tool, host, workspace, conversationId}. In the browser, Describe change attaches a reason to the next version; ordinary typing does not.',
  ],
  acceptPrompt: 'Please click the button below to accept this invitation.',
};

export const DEFAULT_MCP_INSTRUCTIONS_WRITE =
  'Leonardo Wiki (Docmost LT4). Pages carry Sectio frontmatter. ' +
  'Classes and relations: get_page reference:ontology-glossary (Ontology glossary). ' +
  'Use find to list a page and the tree under it. find is Linux find: path, shell globs, and depth (-maxdepth). ' +
  'Use search_pages for full text, get_page to read Markdown + envelope. ' +
  'Find the narrowest Hub, Programme, Project, or Service for the work — if several fit, ask the user. ' +
  'Register that page in the local project AGENTS.md. That page and its children are the single source of truth for the project. ' +
  'Write there, not beside it. If a fact belongs on another page, confirm with the user first. ' +
  'AGENTS.md and README hold pointers only; do not duplicate the page. SoT documentation lives on the wiki page itself. ' +
  'create_page, update_page, set_properties and verify_page require reason and provenance ' +
  '({tool, host, workspace, conversationId}). Only Hub may be a root. ' +
  'Owner must be a Person page. Task needs a Monday link in externalRefs.';

export const DEFAULT_MCP_INSTRUCTIONS_READ =
  'Leonardo Wiki (Docmost LT4). Pages carry Sectio frontmatter. ' +
  'Classes and relations: get_page reference:ontology-glossary (Ontology glossary). ' +
  'Use find to list a page and the tree under it. find is Linux find: path, shell globs, and depth (-maxdepth). ' +
  'Use search_pages for full text, get_page to read Markdown + envelope. ' +
  'Find the narrowest Hub, Programme, Project, or Service for the work — if several fit, ask the user. ' +
  'Register that page in the local project AGENTS.md. That page and its children are the single source of truth. ' +
  'AGENTS.md holds the pointer; the page holds the content. This connection is read-only.';
