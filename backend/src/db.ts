import { PrismaClient } from '@prisma/client';

export const prisma = new PrismaClient();

export function getDb(): PrismaClient {
  return prisma;
}