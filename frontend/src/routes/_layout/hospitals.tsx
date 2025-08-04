import { Badge, Box, Container, Heading, Table, Text } from "@chakra-ui/react"
import { useQuery, useQueryClient } from "@tanstack/react-query"
import { createFileRoute } from "@tanstack/react-router"

import { type HospitalPublic, type UserPublic, HospitalsService } from "@/client"
import AddHospital from "@/components/Admin/AddHospital"
import useAuth from "@/hooks/useAuth"

export const Route = createFileRoute("/_layout/hospitals")({
  component: Hospitals,
})

function HospitalsTable() {
  const { data: hospitals, isLoading } = useQuery({
    queryKey: ["hospitals"],
    queryFn: () => HospitalsService.readHospitals({ limit: 100 }),
  })

  if (isLoading) {
    return (
      <Box textAlign="center" py={8}>
        <Text>Loading hospitals...</Text>
      </Box>
    )
  }

  if (!hospitals || hospitals.length === 0) {
    return (
      <Box textAlign="center" py={8}>
        <Text color="gray.500">No hospitals found. Add one to get started.</Text>
      </Box>
    )
  }

  return (
    <Table.Root size={{ base: "sm", md: "md" }}>
      <Table.Header>
        <Table.Row>
          <Table.ColumnHeader>Hospital Name</Table.ColumnHeader>
          <Table.ColumnHeader>ID</Table.ColumnHeader>
          <Table.ColumnHeader>Status</Table.ColumnHeader>
        </Table.Row>
      </Table.Header>
      <Table.Body>
        {hospitals.map((hospital: HospitalPublic) => (
          <Table.Row key={hospital.id}>
            <Table.Cell fontWeight="medium">{hospital.name}</Table.Cell>
            <Table.Cell>
              <Text fontSize="xs" color="gray.600" fontFamily="mono">
                {hospital.id}
              </Text>
            </Table.Cell>
            <Table.Cell>
              <Badge colorScheme="green">Active</Badge>
            </Table.Cell>
          </Table.Row>
        ))}
      </Table.Body>
    </Table.Root>
  )
}

function Hospitals() {
  const queryClient = useQueryClient()
  const currentUser = queryClient.getQueryData<UserPublic>(["currentUser"])
  const { user } = useAuth()

  // Check if user is admin
  if (!currentUser?.is_superuser && !user?.is_superuser) {
    return (
      <Container maxW="full" py={12}>
        <Box textAlign="center">
          <Heading size="lg" mb={4}>Access Denied</Heading>
          <Text color="gray.600">
            You don't have permission to access this page. Only administrators can manage hospitals.
          </Text>
        </Box>
      </Container>
    )
  }

  return (
    <Container maxW="full">
      <Heading size="lg" pt={12}>
        Hospitals Management
      </Heading>
      <Text color="gray.600" mt={2} mb={6}>
        Manage hospitals in the system. Users can be assigned to hospitals for feedback campaigns.
      </Text>

      <AddHospital />
      <HospitalsTable />
    </Container>
  )
}