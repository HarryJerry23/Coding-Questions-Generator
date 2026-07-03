// Compatibility shim — re-exports the new shadcn-style primitives so existing
// `import { Button, Card, Badge, Field, Input, Textarea } from "@/components/ui"` keep working.
export { Button } from "./ui/button";
export { Card, CardHeader, CardTitle, CardDescription, CardContent } from "./ui/card";
export { Badge } from "./ui/badge";
export { Input, Textarea, Field, Select } from "./ui/input";
