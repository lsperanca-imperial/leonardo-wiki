import { Module, forwardRef } from '@nestjs/common';
import { WorkspaceService } from './services/workspace.service';
import { WorkspaceController } from './controllers/workspace.controller';
import { SpaceModule } from '../space/space.module';
import { WorkspaceInvitationService } from './services/workspace-invitation.service';
import { TokenModule } from '../auth/token.module';
import { IntegrationModule } from '../integration/integration.module';
import { LeonardoModule } from '../../leonardo/leonardo.module';

@Module({
  imports: [
    SpaceModule,
    TokenModule,
    IntegrationModule,
    forwardRef(() => LeonardoModule),
  ],
  controllers: [WorkspaceController],
  providers: [WorkspaceService, WorkspaceInvitationService],
  exports: [WorkspaceService],
})
export class WorkspaceModule {}
