import {
  Body,
  Controller,
  ForbiddenException,
  Get,
  HttpCode,
  HttpStatus,
  Post,
  UseGuards,
} from '@nestjs/common';
import { JwtAuthGuard } from '../../common/guards/jwt-auth.guard';
import { AuthUser } from '../../common/decorators/auth-user.decorator';
import { AuthWorkspace } from '../../common/decorators/auth-workspace.decorator';
import { User, Workspace } from '@docmost/db/types/entity.types';
import WorkspaceAbilityFactory from '../../core/casl/abilities/workspace-ability.factory';
import {
  WorkspaceCaslAction,
  WorkspaceCaslSubject,
} from '../../core/casl/interfaces/workspace-ability.type';
import { WorkspaceOptionService } from './workspace-option.service';
import { InviteEmailOption } from './workspace-option.defaults';

@Controller('workspace/options')
@UseGuards(JwtAuthGuard)
export class WorkspaceOptionController {
  constructor(
    private readonly options: WorkspaceOptionService,
    private readonly ability: WorkspaceAbilityFactory,
  ) {}

  @Get()
  async list(@AuthUser() user: User, @AuthWorkspace() workspace: Workspace) {
    this.assertManage(user, workspace);
    await this.options.ensureDefaults(workspace.id);
    const inviteEmail = await this.options.getInviteEmail(workspace.id);
    const mcpWrite = await this.options.getMcpInstructions(workspace.id, true);
    const mcpRead = await this.options.getMcpInstructions(workspace.id, false);
    return {
      invite_email: inviteEmail,
      mcp_instructions: { write: mcpWrite, read: mcpRead },
    };
  }

  @HttpCode(HttpStatus.OK)
  @Post('invite-email')
  async setInvite(
    @AuthUser() user: User,
    @AuthWorkspace() workspace: Workspace,
    @Body() body: InviteEmailOption,
  ) {
    this.assertManage(user, workspace);
    return {
      invite_email: await this.options.setInviteEmail(workspace.id, body),
    };
  }

  @HttpCode(HttpStatus.OK)
  @Post('mcp-instructions')
  async setMcp(
    @AuthUser() user: User,
    @AuthWorkspace() workspace: Workspace,
    @Body() body: { write?: string; read?: string },
  ) {
    this.assertManage(user, workspace);
    return {
      mcp_instructions: await this.options.setMcpInstructions(workspace.id, {
        write: body.write ?? '',
        read: body.read ?? '',
      }),
    };
  }

  private assertManage(user: User, workspace: Workspace) {
    const ability = this.ability.createForUser(user, workspace);
    if (
      ability.cannot(
        WorkspaceCaslAction.Manage,
        WorkspaceCaslSubject.Settings,
      )
    ) {
      throw new ForbiddenException();
    }
  }
}
