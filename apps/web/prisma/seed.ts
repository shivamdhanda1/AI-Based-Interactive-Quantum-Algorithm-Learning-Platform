import { PrismaClient, Role } from "@prisma/client";

const prisma = new PrismaClient();

const BELL_STARTER_IR = {
  version: "1.0",
  qubits: 2,
  cbits: 2,
  ops: [
    { id: "a1", gate: "h", targets: [0], col: 0 },
    { id: "a2", gate: "x", controls: [0], targets: [1], col: 1 },
    { id: "a3", gate: "measure", targets: [0, 1], cbits: [0, 1], col: 2 },
  ],
};

async function main(): Promise<void> {
  const instructor = await prisma.user.upsert({
    where: { email: "instructor@quantum.local" },
    update: { name: "Dr. Ada Quantum", role: Role.instructor },
    create: {
      email: "instructor@quantum.local",
      name: "Dr. Ada Quantum",
      role: Role.instructor,
    },
  });

  await prisma.user.upsert({
    where: { email: "student@quantum.local" },
    update: { name: "Alice Qubit", role: Role.student },
    create: {
      email: "student@quantum.local",
      name: "Alice Qubit",
      role: Role.student,
    },
  });

  const qubitsModule = await prisma.module.upsert({
    where: { slug: "qubits" },
    update: { title: "Qubits & Bloch Sphere", orderIdx: 1, prerequisites: [] },
    create: {
      slug: "qubits",
      title: "Qubits & Bloch Sphere",
      orderIdx: 1,
      prerequisites: [],
    },
  });

  const lesson = await prisma.lesson.upsert({
    where: {
      moduleId_slug: {
        moduleId: qubitsModule.id,
        slug: "single-qubit-states",
      },
    },
    update: {
      title: "Single-Qubit States & Measurement",
      orderIdx: 1,
      contentMd:
        "# Single-Qubit States\n\nExplore $|0\\rangle$, $|1\\rangle$, and basis measurements on the Bloch sphere.",
      starterCircuit: {
        version: "1.0",
        qubits: 1,
        cbits: 1,
        ops: [{ id: "g1", gate: "h", targets: [0], col: 0 }],
      },
    },
    create: {
      moduleId: qubitsModule.id,
      slug: "single-qubit-states",
      title: "Single-Qubit States & Measurement",
      orderIdx: 1,
      contentMd:
        "# Single-Qubit States\n\nExplore $|0\\rangle$, $|1\\rangle$, and basis measurements on the Bloch sphere.",
      starterCircuit: {
        version: "1.0",
        qubits: 1,
        cbits: 1,
        ops: [{ id: "g1", gate: "h", targets: [0], col: 0 }],
      },
    },
  });

  const existingChallenge = await prisma.challenge.findFirst({
    where: { authorId: instructor.id, title: "Prepare a Bell State" },
  });

  if (!existingChallenge) {
    await prisma.challenge.create({
      data: {
        authorId: instructor.id,
        lessonId: lesson.id,
        title: "Prepare a Bell State",
        descMd: "Create an equal superposition of $|00\\rangle$ and $|11\\rangle$ across two qubits.",
        starterIr: BELL_STARTER_IR,
        testCases: [
          {
            id: "t1",
            type: "counts",
            expected: { "00": 0.5, "11": 0.5 },
            tolerance: 0.05,
            weight: 100,
            hidden: false,
          },
        ],
        maxScore: 100,
        difficulty: 1,
      },
    });
  }
}

main()
  .catch((err: unknown) => {
    console.error("Prisma seed failed:", err);
    process.exitCode = 1;
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
