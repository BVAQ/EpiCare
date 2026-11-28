import { zodResolver } from '@hookform/resolvers/zod';
import { useForm } from 'react-hook-form';
import { Navigate, useLocation, useNavigate } from 'react-router-dom';
import type { Location } from 'react-router-dom';
import { z } from 'zod';

import { useAuth } from '@/shared/auth/AuthContext';
import { Button } from '@/shared/ui/primitives/button';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/shared/ui/primitives/card';
import { Input } from '@/shared/ui/primitives/input';
import { Label } from '@/shared/ui/primitives/label';
import { HOSPITAL_ROLES, ROLE_LABELS, ROLES } from '@/types/role';

const LoginSchema = z.object({
  displayName: z.string().trim().min(1, 'Nhập tên hiển thị'),
  role: z.enum(ROLES),
});
type LoginForm = z.infer<typeof LoginSchema>;

/**
 * PLACEHOLDER. No credentials are checked and no API is called: submitting
 * only stores a fake user in AuthContext so the portal shell can be built
 * before the real auth endpoints exist.
 */
export function LoginPage() {
  const { isAuthenticated, signIn } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: Location } | null)?.from?.pathname ?? '/';

  const form = useForm<LoginForm>({
    resolver: zodResolver(LoginSchema),
    defaultValues: { displayName: 'BS. Nguyễn Văn A', role: 'NEUROLOGIST' },
  });

  if (isAuthenticated) return <Navigate to={from} replace />;

  const onSubmit = form.handleSubmit((values) => {
    signIn({
      id: `dev-${values.role.toLowerCase()}`,
      displayName: values.displayName,
      role: values.role,
      departmentId: null,
    });
    navigate(from, { replace: true });
  });

  const { errors } = form.formState;

  return (
    <div className="flex min-h-screen items-center justify-center bg-secondary/40 p-4">
      <Card className="w-full max-w-sm">
        <CardHeader>
          <CardTitle>Đăng nhập EpiCare</CardTitle>
          <CardDescription>
            Môi trường phát triển: chưa có xác thực thật, chọn vai trò để vào hệ thống.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={onSubmit} className="space-y-4" noValidate>
            <div className="space-y-2">
              <Label htmlFor="displayName">Tên hiển thị</Label>
              <Input
                id="displayName"
                autoComplete="name"
                aria-invalid={!!errors.displayName}
                {...form.register('displayName')}
              />
              {errors.displayName && (
                <p className="text-xs text-destructive">{errors.displayName.message}</p>
              )}
            </div>
            <div className="space-y-2">
              <Label htmlFor="role">Vai trò</Label>
              <select
                id="role"
                className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 text-sm shadow-sm focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
                {...form.register('role')}
              >
                {HOSPITAL_ROLES.map((role) => (
                  <option key={role} value={role}>
                    {ROLE_LABELS[role]}
                  </option>
                ))}
              </select>
            </div>
            <Button type="submit" className="w-full">
              Đăng nhập
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
