import { Injectable, Logger, Optional } from '@nestjs/common';
import { InjectQueue } from '@nestjs/bullmq';
import { Queue } from 'bullmq';
import { sql } from 'kysely';
import { InjectKysely } from 'nestjs-kysely';
import { KyselyDB, KyselyTransaction } from '@docmost/db/types/kysely.types';
import { QueueJob, QueueName } from '../../../integrations/queue/constants';
import { IVerificationInvalidatedJob } from '../../../integrations/queue/constants/queue.interface';
import { PageHistoryRepo } from '@docmost/db/repos/page/page-history.repo';
import { WsService } from '../../../ws/ws.service';
import {
  isMachineAuth,
  shouldInvalidateForActor,
  shouldInvalidateVerification,
  shouldRecordLegacyBaseline,
} from './page-verification-invalidation.utils';
import {
  InvalidateForEditInput,
  PageVerificationInvalidation,
} from './page-verification-invalidation.types';

@Injectable()
export class PageVerificationInvalidationService {
  private readonly logger = new Logger(
    PageVerificationInvalidationService.name,
  );

  constructor(
    @InjectQueue(QueueName.NOTIFICATION_QUEUE)
    private readonly notificationQueue: Queue,
    private readonly pageHistoryRepo: PageHistoryRepo,
    @InjectKysely() private readonly db: KyselyDB,
    @Optional() private readonly wsService?: WsService,
  ) {}

  /**
   * Agent accounts and API/OAuth clients always clear verification.
   * Human sessions still go through invalidateForEdit (cross-human check).
   */
  async clearsVerification(
    user: { id?: string; apiKey?: unknown; authType?: string } | null | undefined,
  ): Promise<boolean> {
    if (isMachineAuth(user)) return true;
    if (!user?.id) return false;
    try {
      const found = await sql<{ ok: number }>`
        select 1 as ok from leonardo_agents
        where user_id = ${user.id}::uuid and retired_at is null
        limit 1
      `.execute(this.db);
      return found.rows.length > 0;
    } catch (err) {
      this.logger.warn(
        `Could not tell whether ${user.id} is an agent: ${err?.['message'] ?? err}`,
      );
      return false;
    }
  }

  async invalidateForEdit(
    input: InvalidateForEditInput,
    trx: KyselyTransaction,
  ): Promise<PageVerificationInvalidation | null> {
    const verification = await trx
      .selectFrom('pageVerifications')
      .select([
        'id',
        'pageId',
        'spaceId',
        'workspaceId',
        'type',
        'status',
        'verifiedAt',
        'verifiedById',
        'requestedAt',
        'expiresAt',
        'invalidatedAt',
        'verifiedHistoryId',
      ])
      .where('pageId', '=', input.pageId)
      .forUpdate()
      .executeTakeFirst();

    const now = new Date();
    if (
      !verification ||
      !shouldInvalidateVerification(verification, input.changedAt, now) ||
      !shouldInvalidateForActor(
        verification,
        input.userId,
        !!input.alwaysInvalidate,
      ) ||
      !input.isMeaningfulChange()
    ) {
      return null;
    }

    const isQms = verification.type === 'qms';

    let verifiedHistoryId: string | undefined;
    if (shouldRecordLegacyBaseline(verification)) {
      const prev = await input.loadPreviousState();
      const baseline = await this.pageHistoryRepo.saveHistory(prev, {
        contributorIds: [],
        trx,
      });
      verifiedHistoryId = baseline.id;
    }
    await trx
      .updateTable('pageVerifications')
      .set({
        invalidatedAt: now,
        invalidatedById: input.userId,
        updatedAt: now,
        ...(verifiedHistoryId && { verifiedHistoryId }),
        ...(isQms && {
          status: 'draft',
          rejectedAt: null,
          rejectedById: null,
          rejectionComment: null,
          rejectedHistoryId: null,
        }),
      })
      .where('id', '=', verification.id)
      .execute();

    return {
      verificationId: verification.id,
      pageId: verification.pageId,
      spaceId: verification.spaceId,
      workspaceId: verification.workspaceId,
      verificationType: verification.type,
      previousStatus: isQms ? verification.status : 'verified',
      newStatus: isQms ? 'draft' : 'invalidated',
    };
  }

  async notifyInvalidated(
    invalidation: PageVerificationInvalidation,
    actorId: string | null,
    source: 'content' | 'title',
  ): Promise<void> {
    if (this.wsService) {
      try {
        await this.wsService.emitCommentEvent(
          invalidation.spaceId,
          invalidation.pageId,
          {
            operation: 'verificationUpdated',
            pageId: invalidation.pageId,
          },
        );
      } catch (err) {
        this.logger.warn(
          `verificationUpdated could not be sent: ${err?.['message'] ?? err}`,
        );
      }
    }

    const job: IVerificationInvalidatedJob = {
      ...invalidation,
      actorId,
      source,
    };
    try {
      await this.notificationQueue.add(
        QueueJob.PAGE_VERIFICATION_INVALIDATED,
        job,
        { removeOnComplete: true },
      );
    } catch (err) {
      this.logger.error(
        { err, pageId: invalidation.pageId },
        'Failed to queue page verification invalidation',
      );
    }
  }
}
