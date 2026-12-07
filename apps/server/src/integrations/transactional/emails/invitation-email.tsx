import { Section, Text } from '../components';
import * as React from 'react';
import { content, paragraph } from '../css/styles';
import { EmailButton, MailBody } from '../partials/partials';

interface Props {
  inviteLink: string;
  expiresInDays: number;
  invitedByName: string;
  message?: string | null;
}

export const InvitationEmail = ({
  inviteLink,
  expiresInDays,
  invitedByName,
  message,
}: Props) => {
  return (
    <MailBody>
      <Section style={content}>
        <Text style={paragraph}>Hi there,</Text>
        <Text style={paragraph}>
          You have been invited to the Leonardo Wiki — the Centre knowledge
          tree (Docmost LT4): hubs, programmes, projects, and people.
        </Text>
        <Text style={paragraph}>
          Agent rule: find the narrowest Hub, Programme, Project, or Service
          for the work; register that page in the repo AGENTS.md; keep lasting
          context on that page. AGENTS.md holds the pointer; the page holds the
          content. Writes need reason and provenance.
        </Text>
        <Text style={paragraph}>
          After you accept: Home → Settings → Agents → choose a name and add an
          agent → mint key → ask your Claude instance where to put the key. The
          agent inherits your rights.
        </Text>
        {message && (
          <>
            {invitedByName && (
              <Text style={paragraph}>
                Message from <strong>{invitedByName}</strong>:
              </Text>
            )}
            <Text
              style={{
                ...paragraph,
                fontStyle: 'italic',
                lineHeight: '22px',
                wordBreak: 'break-word',
              }}
            >
              &ldquo;
              {message.split('\n').map((line, index) => (
                <React.Fragment key={index}>
                  {index > 0 && <br />}
                  {line}
                </React.Fragment>
              ))}
              &rdquo;
            </Text>
          </>
        )}
        <Text style={paragraph}>
          Please click the button below to accept this invitation.
        </Text>
        <Text style={paragraph}>
          This link is valid for {expiresInDays} days.
        </Text>
      </Section>
      <EmailButton href={inviteLink} noTrack>
        Accept Invite
      </EmailButton>
    </MailBody>
  );
};

export default InvitationEmail;
