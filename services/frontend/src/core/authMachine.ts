import { setup, assign, fromPromise } from 'xstate';
import { API_ROUTES } from '../config/constants';

export interface ClientPrincipal {
  identityProvider: string;
  userId: string;
  userDetails: string;
  userRoles: string[];
}

export interface AuthContext {
  session: ClientPrincipal | null;
  error: Error | null;
  isTechnician: boolean | null;
}

const fetchAuthSession = fromPromise<ClientPrincipal | null, void>(async () => {
  const res = await fetch('/.auth/me');
  if (!res.ok) {
    throw new Error(`Authentication frame payload network error: ${String(res.status)}`);
  }
  const data = await res.json();
  return data.clientPrincipal || null;
});

const fetchTechAuth = fromPromise<boolean, { email: string }>(async ({ input }) => {
  const res = await fetch(API_ROUTES.TECH_AUTH(input.email));
  if (!res.ok) {
    throw new Error(`Tech auth check failed: ${String(res.status)}`);
  }
  const data = await res.json();
  return data.is_technician as boolean;
});

export const authMachine = setup({
  types: {
    context: {} as AuthContext,
    events: {} as { type: 'RETRY' },
  },
  actors: {
    fetchAuthSession,
    fetchTechAuth,
  },
  guards: {
    hasRequiredRole: ({ context }) => !!context.session?.userRoles?.includes('fieldtime_rh'),
    isAuthenticated: ({ context }) => !!context.session,
    isTechnician: ({ context }) => context.isTechnician === true,
  },
}).createMachine({
  id: 'authMachine',
  initial: 'CHECKING_SESSION',
  context: {
    session: null,
    error: null,
    isTechnician: null,
  },
  states: {
    CHECKING_SESSION: {
      invoke: {
        src: 'fetchAuthSession',
        onDone: {
          target: 'EVALUATING_PERMISSIONS',
          actions: assign({ session: ({ event }) => event.output }),
        },
        onError: {
          target: 'FATAL_ERROR',
          actions: assign({ error: ({ event }) => event.error as Error }),
        },
      },
    },
    EVALUATING_PERMISSIONS: {
      always: [
        { guard: 'hasRequiredRole', target: 'AUTHORIZED' },
        { guard: 'isAuthenticated', target: 'CHECKING_TECH' },
        { target: 'UNAUTHENTICATED' },
      ],
    },
    CHECKING_TECH: {
      invoke: {
        src: 'fetchTechAuth',
        input: ({ context }) => ({ email: context.session!.userDetails }),
        onDone: {
          target: 'EVALUATING_TECH_RESULT',
          actions: assign({ isTechnician: ({ event }) => event.output }),
        },
        onError: {
          target: 'UNAUTHORIZED',
        },
      },
    },
    EVALUATING_TECH_RESULT: {
      always: [{ guard: 'isTechnician', target: 'AUTHORIZED_TECH' }, { target: 'UNAUTHORIZED' }],
    },
    UNAUTHENTICATED: {
      type: 'final',
    },
    UNAUTHORIZED: {
      type: 'final',
    },
    AUTHORIZED: {
      type: 'final',
    },
    AUTHORIZED_TECH: {
      type: 'final',
    },
    FATAL_ERROR: {
      on: {
        RETRY: { target: 'CHECKING_SESSION' },
      },
    },
  },
});
