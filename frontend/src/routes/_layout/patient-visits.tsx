import {
  Container,
  Heading,
  Stack,
  Text,
  Box,
  HStack,
  Badge,
  Spinner,
  Center,
  IconButton,
  Button,
  VStack,
  Input,
  Textarea,
} from "@chakra-ui/react"
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { createFileRoute } from "@tanstack/react-router"
import { useState } from "react"
import { type SubmitHandler, useForm } from "react-hook-form"
import { FiPlus, FiCalendar, FiUser, FiEdit2, FiClipboard } from "react-icons/fi"

import { VisitsService, SurveysService, type ApiError } from "@/client"
import useAuth from "@/hooks/useAuth"
import useCustomToast from "@/hooks/useCustomToast"
import { handleError } from "@/utils"
import { Field } from "@/components/ui/field"
import {
  DialogRoot,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogBody,
  DialogFooter,
  DialogActionTrigger,
  DialogCloseTrigger,
} from "@/components/ui/dialog"
import { Table } from "@chakra-ui/react"

export const Route = createFileRoute("/_layout/patient-visits")({
  component: PatientVisits,
})

interface VisitFormData {
  patient_id: string
  campaign_id: string
  diagnosis: string
  detail: string
}

interface OutcomeFormData {
  diagnosis: string
  detail: string
}

function PatientVisits() {
  const { user } = useAuth()
  const queryClient = useQueryClient()
  const { showSuccessToast } = useCustomToast()
  const [isCreateOpen, setIsCreateOpen] = useState(false)
  const [selectedVisit, setSelectedVisit] = useState<any>(null)
  const [isOutcomeOpen, setIsOutcomeOpen] = useState(false)

  // Check if user is a doctor
  const isDoctor = (user as any)?.user_type?.name === "doctor"

  // Fetch visits
  const { data: visits, isLoading: visitsLoading } = useQuery({
    queryKey: ["my-visits"],
    queryFn: () => VisitsService.getMyVisits({}),
    enabled: isDoctor,
  })

  // Fetch patients list
  const { data: patients } = useQuery({
    queryKey: ["patients-list"],
    queryFn: () => VisitsService.getPatientsList(),
    enabled: isDoctor && isCreateOpen,
  })

  // Fetch campaigns for doctor's hospital
  const { data: campaigns } = useQuery({
    queryKey: ["hospital-campaigns"],
    queryFn: () => SurveysService.readCampaigns({ activeOnly: true }),
    enabled: isDoctor && isCreateOpen,
  })

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<VisitFormData>()

  const {
    register: registerOutcome,
    handleSubmit: handleSubmitOutcome,
    reset: resetOutcome,
    setValue: setOutcomeValue,
    formState: { errors: outcomeErrors, isSubmitting: isSubmittingOutcome },
  } = useForm<OutcomeFormData>()

  const createVisitMutation = useMutation({
    mutationFn: async (data: VisitFormData) => {
      // Make direct API call since the generated client has wrong types
      const apiUrl = import.meta.env.VITE_API_URL || "";
      const response = await fetch(`${apiUrl}/api/v1/visits/`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${localStorage.getItem("access_token")}`,
        },
        body: JSON.stringify({
          visit_in: {
            patient_id: data.patient_id,
            campaign_id: data.campaign_id || undefined,
            visited_at: new Date().toISOString(),
            doctor_id: user?.id || "", // Will be overridden by backend
          },
          outcome_in: data.diagnosis ? {
            diagnosis: data.diagnosis,
            detail: data.detail,
            doctor_id: user?.id || "", // Will be overridden by backend
            patient_visit_id: "", // Will be set by backend
          } : null,
        }),
      });
      
      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || "Failed to create visit");
      }
      
      return response.json();
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["my-visits"] })
      showSuccessToast("Patient visit created successfully")
      setIsCreateOpen(false)
      reset()
    },
    onError: (error: ApiError) => {
      handleError(error)
    },
  })

  const updateOutcomeMutation = useMutation({
    mutationFn: async ({ visitId, data }: { visitId: string; data: OutcomeFormData }) => {
      const apiUrl = import.meta.env.VITE_API_URL || "";
      const response = await fetch(`${apiUrl}/api/v1/visits/${visitId}/outcome`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${localStorage.getItem("access_token")}`,
        },
        body: JSON.stringify({
          diagnosis: data.diagnosis,
          detail: data.detail,
          doctor_id: user?.id || "", // Will be overridden by backend
          patient_visit_id: visitId, // Will be overridden by backend
        }),
      });
      
      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || "Failed to update outcome");
      }
      
      return response.json();
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["my-visits"] })
      showSuccessToast("Visit outcome updated successfully")
      setIsOutcomeOpen(false)
      resetOutcome()
      setSelectedVisit(null)
    },
    onError: (error: ApiError) => {
      handleError(error)
    },
  })

  const onSubmit: SubmitHandler<VisitFormData> = async (data) => {
    await createVisitMutation.mutateAsync(data)
  }

  const onSubmitOutcome: SubmitHandler<OutcomeFormData> = async (data) => {
    if (selectedVisit) {
      await updateOutcomeMutation.mutateAsync({ visitId: selectedVisit.id, data })
    }
  }

  const openOutcomeDialog = (visit: any) => {
    setSelectedVisit(visit)
    if (visit.outcome) {
      setOutcomeValue("diagnosis", visit.outcome.diagnosis)
      setOutcomeValue("detail", visit.outcome.detail)
    } else {
      resetOutcome()
    }
    setIsOutcomeOpen(true)
  }

  if (!isDoctor) {
    return (
      <Container maxW="container.lg" py={8}>
        <Box p={8} textAlign="center" color="gray.600">
          <Text>Only doctors can access patient visits.</Text>
        </Box>
      </Container>
    )
  }

  if (visitsLoading) {
    return (
      <Center h="50vh">
        <Spinner size="xl" />
      </Center>
    )
  }

  return (
    <Container maxW="container.lg" py={8}>
      <Stack gap={6}>
        <HStack justify="space-between">
          <Box>
            <Heading size="lg">Patient Visits</Heading>
            <Text color="gray.600" mt={2}>
              Manage your patient visits and outcomes
            </Text>
          </Box>
          <Button
            colorScheme="blue"
            onClick={() => setIsCreateOpen(true)}
          >
            <FiPlus />
            New Visit
          </Button>
        </HStack>

        {visits && visits.length > 0 ? (
          <Table.Root>
            <Table.Header>
              <Table.Row>
                <Table.ColumnHeader>Date</Table.ColumnHeader>
                <Table.ColumnHeader>Patient</Table.ColumnHeader>
                <Table.ColumnHeader>Campaign</Table.ColumnHeader>
                <Table.ColumnHeader>Diagnosis</Table.ColumnHeader>
                <Table.ColumnHeader>Status</Table.ColumnHeader>
                <Table.ColumnHeader>Actions</Table.ColumnHeader>
              </Table.Row>
            </Table.Header>
            <Table.Body>
              {(visits as any[]).map((visit) => (
                <Table.Row key={visit.id}>
                  <Table.Cell>
                    <HStack gap={2}>
                      <FiCalendar />
                      <Text>
                        {new Date(visit.visited_at).toLocaleDateString()}
                      </Text>
                    </HStack>
                  </Table.Cell>
                  <Table.Cell>
                    <VStack align="start" gap={0}>
                      <HStack gap={2}>
                        <FiUser />
                        <Text fontWeight="medium">
                          {visit.patient?.full_name || "Unknown"}
                        </Text>
                      </HStack>
                      <Text fontSize="sm" color="gray.600">
                        {visit.patient?.email}
                      </Text>
                    </VStack>
                  </Table.Cell>
                  <Table.Cell>
                    {visit.campaign ? (
                      <HStack gap={1}>
                        <FiClipboard />
                        <Text fontSize="sm">{visit.campaign.name}</Text>
                      </HStack>
                    ) : (
                      <Text color="gray.500" fontSize="sm">No campaign</Text>
                    )}
                  </Table.Cell>
                  <Table.Cell>
                    {visit.outcome?.diagnosis || (
                      <Text color="gray.500">No diagnosis</Text>
                    )}
                  </Table.Cell>
                  <Table.Cell>
                    <Badge colorScheme={visit.outcome ? "green" : "yellow"}>
                      {visit.outcome ? "Complete" : "Pending"}
                    </Badge>
                  </Table.Cell>
                  <Table.Cell>
                    <IconButton
                      aria-label="Edit outcome"
                      variant="ghost"
                      size="sm"
                      onClick={() => openOutcomeDialog(visit)}
                    >
                      <FiEdit2 />
                    </IconButton>
                  </Table.Cell>
                </Table.Row>
              ))}
            </Table.Body>
          </Table.Root>
        ) : (
          <Box p={8} textAlign="center" color="gray.600" borderWidth={1} borderRadius="md" borderColor="gray.200">
            <Text>No patient visits yet.</Text>
            <Text fontSize="sm" mt={2}>
              Create your first patient visit to get started.
            </Text>
          </Box>
        )}
      </Stack>

      {/* Create Visit Dialog */}
      <DialogRoot open={isCreateOpen} onOpenChange={({ open }) => setIsCreateOpen(open)}>
        <DialogContent>
          <form onSubmit={handleSubmit(onSubmit)}>
            <DialogHeader>
              <DialogTitle>Create Patient Visit</DialogTitle>
            </DialogHeader>
            <DialogBody>
              <VStack gap={4}>
                <Field
                  label="Patient"
                  required
                  invalid={!!errors.patient_id}
                  errorText={errors.patient_id?.message}
                >
                  <select
                    {...register("patient_id", {
                      required: "Please select a patient",
                    })}
                    style={{
                      width: "100%",
                      padding: "0.5rem",
                      borderRadius: "0.375rem",
                      border: "1px solid #e2e8f0",
                      backgroundColor: "white",
                      fontSize: "1rem",
                    }}
                  >
                    <option value="">Select a patient</option>
                    {patients?.map((patient: any) => (
                      <option key={patient.id} value={patient.id}>
                        {patient.full_name} ({patient.email})
                        {patient.hospital && ` - ${patient.hospital.name}`}
                      </option>
                    ))}
                  </select>
                </Field>

                <Field
                  label="Campaign (Optional)"
                  invalid={!!errors.campaign_id}
                  errorText={errors.campaign_id?.message}
                >
                  <select
                    {...register("campaign_id")}
                    style={{
                      width: "100%",
                      padding: "0.5rem",
                      borderRadius: "0.375rem",
                      border: "1px solid #e2e8f0",
                      backgroundColor: "white",
                      fontSize: "1rem",
                    }}
                  >
                    <option value="">No campaign</option>
                    {campaigns?.map((campaign: any) => (
                      <option key={campaign.id} value={campaign.id}>
                        {campaign.name}
                      </option>
                    ))}
                  </select>
                </Field>

                <Field
                  label="Initial Diagnosis (Optional)"
                  invalid={!!errors.diagnosis}
                  errorText={errors.diagnosis?.message}
                >
                  <Input
                    {...register("diagnosis")}
                    placeholder="Enter diagnosis"
                  />
                </Field>

                <Field
                  label="Visit Details (Optional)"
                  invalid={!!errors.detail}
                  errorText={errors.detail?.message}
                >
                  <Textarea
                    {...register("detail")}
                    placeholder="Enter detailed notes about the visit"
                    rows={3}
                  />
                </Field>
              </VStack>
            </DialogBody>
            <DialogFooter gap={2}>
              <DialogActionTrigger asChild>
                <Button variant="outline">Cancel</Button>
              </DialogActionTrigger>
              <Button
                type="submit"
                colorScheme="blue"
                loading={isSubmitting}
              >
                Create Visit
              </Button>
            </DialogFooter>
          </form>
          <DialogCloseTrigger />
        </DialogContent>
      </DialogRoot>

      {/* Update Outcome Dialog */}
      <DialogRoot open={isOutcomeOpen} onOpenChange={({ open }) => setIsOutcomeOpen(open)}>
        <DialogContent>
          <form onSubmit={handleSubmitOutcome(onSubmitOutcome)}>
            <DialogHeader>
              <DialogTitle>
                {selectedVisit?.outcome ? "Update" : "Add"} Visit Outcome
              </DialogTitle>
            </DialogHeader>
            <DialogBody>
              <VStack gap={4}>
                <Text fontSize="sm" color="gray.600">
                  Patient: {selectedVisit?.patient?.full_name}
                </Text>
                
                <Field
                  label="Diagnosis"
                  required
                  invalid={!!outcomeErrors.diagnosis}
                  errorText={outcomeErrors.diagnosis?.message}
                >
                  <Input
                    {...registerOutcome("diagnosis", {
                      required: "Diagnosis is required",
                    })}
                    placeholder="Enter diagnosis"
                  />
                </Field>

                <Field
                  label="Outcome Details"
                  required
                  invalid={!!outcomeErrors.detail}
                  errorText={outcomeErrors.detail?.message}
                >
                  <Textarea
                    {...registerOutcome("detail", {
                      required: "Outcome details are required",
                    })}
                    placeholder="Enter detailed notes about the outcome"
                    rows={5}
                  />
                </Field>
              </VStack>
            </DialogBody>
            <DialogFooter gap={2}>
              <DialogActionTrigger asChild>
                <Button variant="outline">Cancel</Button>
              </DialogActionTrigger>
              <Button
                type="submit"
                colorScheme="blue"
                loading={isSubmittingOutcome}
              >
                {selectedVisit?.outcome ? "Update" : "Add"} Outcome
              </Button>
            </DialogFooter>
          </form>
          <DialogCloseTrigger />
        </DialogContent>
      </DialogRoot>
    </Container>
  )
}