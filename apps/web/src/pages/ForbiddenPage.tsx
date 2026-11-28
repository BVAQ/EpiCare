import { Link } from 'react-router-dom';

import { Button } from '@/shared/ui/primitives/button';

export function ForbiddenPage() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-3 p-6 text-center">
      <p className="text-5xl font-bold text-primary">403</p>
      <h1 className="text-xl font-semibold">Không có quyền truy cập</h1>
      <p className="text-muted-foreground">Vai trò của bạn không được phép xem trang này.</p>
      <Button asChild variant="outline">
        <Link to="/">Về trang chủ</Link>
      </Button>
    </div>
  );
}
