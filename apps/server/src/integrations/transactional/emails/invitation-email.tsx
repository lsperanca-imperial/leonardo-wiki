import { Section, Text } from '../components';
import * as React from 'react';
import { content, paragraph } from '../css/styles';
import { EmailButton, MailBody } from '../partials/partials';

interface Props {
  inviteLink: string;
  expiresInDays: number;
  invitedByName: string;
  message?: string | null;
  /** Body paragraphs from workspace_options.invite_email (bound; no rebuild). */
  paragraphs: string[];
  acceptPrompt: string;
}

export const InvitationEmail = ({
  inviteLink,
  expiresInDays,
  invitedByName,
  message,
  paragraphs,
  acceptPrompt,
}: Props) => {
  return (
    <MailBody>
      <Section style={content}>
        <Text style={paragraph}>Hi there,</Text>
        {paragraphs.map((text, index) => (
          <Text key={index} style={paragraph}>
            {text}
          </Text>
        ))}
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
        <Text style={paragraph}>{acceptPrompt}</Text>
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
