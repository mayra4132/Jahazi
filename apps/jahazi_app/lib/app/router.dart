import 'package:go_router/go_router.dart';
import 'package:jahazi_app/features/authentication/presentation/screens/register_screen.dart';
import 'package:jahazi_app/features/authentication/presentation/screens/sign_in_screen.dart';
import 'package:jahazi_app/features/discovery/presentation/screens/discovery_screen.dart';

final GoRouter appRouter = GoRouter(
  initialLocation: '/',
  routes: <RouteBase>[
    GoRoute(
      path: '/',
      name: 'discovery',
      builder: (context, state) => const DiscoveryScreen(),
    ),
    GoRoute(
      path: '/register',
      name: 'register',
      builder: (context, state) => const RegisterScreen(),
    ),
    GoRoute(
      path: '/sign-in',
      name: 'sign-in',
      builder: (context, state) => const SignInScreen(),
    ),
  ],
);

