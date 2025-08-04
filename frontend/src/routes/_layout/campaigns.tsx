import { Container, Heading, Stack, Text, Box, HStack, Badge, Spinner, Center, IconButton } from "@chakra-ui/react"
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { createFileRoute, Link } from "@tanstack/react-router"
import { useState } from "react"
import { FiEye, FiPause, FiPlay } from "react-icons/fi"
import { SurveysService, HospitalsService, type ApiError, type SurveyCampaignPublic, type HospitalPublic } from "@/client"
import useAuth from "@/hooks/useAuth"
import { handleError } from "@/utils"
import AddCampaign from "@/components/Admin/AddCampaign"
import EditCampaign from "@/components/Admin/EditCampaign"

export const Route = createFileRoute("/_layout/campaigns")({
  component: CampaignManagement,
})

function CampaignManagement() {
  const { user } = useAuth()
  const queryClient = useQueryClient()
  const [_selectedCampaign] = useState<string | null>(null)

  // Check if user is admin
  const isAdmin = user?.is_superuser

  // Fetch hospitals (for superusers)
  const { data: hospitals } = useQuery({
    queryKey: ["hospitals"],
    queryFn: () => HospitalsService.readHospitals({ limit: 100 }),
    enabled: !!user?.is_superuser,
  })

  // Fetch campaigns
  const { data: campaigns, isLoading } = useQuery({
    queryKey: ["campaigns"],
    queryFn: () => SurveysService.readCampaigns({
      activeOnly: false,
    }),
    enabled: !!user && isAdmin,
  })

  // Toggle campaign status mutation
  const toggleCampaignMutation = useMutation({
    mutationFn: async ({ campaignId, isActive }: { campaignId: string; isActive: boolean }) => {
      return SurveysService.updateCampaign({
        campaignId,
        requestBody: { is_active: isActive },
      })
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["campaigns"] })
    },
    onError: (error) => {
      handleError(error as ApiError)
    },
  })

  if (!isAdmin) {
    return (
      <Container maxW="container.lg" py={8}>
        <Box p={8} textAlign="center" color="gray.600">
          <Text>Access denied. Admin privileges required.</Text>
        </Box>
      </Container>
    )
  }

  if (isLoading) {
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
            <Heading size="lg">Survey Campaigns</Heading>
            <Text color="gray.600" mt={2}>
              Manage feedback campaigns for your hospital
            </Text>
          </Box>
          <AddCampaign />
        </HStack>

        {campaigns && campaigns.length > 0 ? (
          <Stack gap={4}>
            {campaigns.map((campaign: SurveyCampaignPublic) => (
              <Box key={campaign.id} p={4} borderWidth={1} borderRadius="md" borderColor="gray.200" bg="white">
                <HStack justify="space-between" align="center">
                  <Box flex={1}>
                    <HStack gap={3} align="center">
                      <Text fontWeight="semibold" fontSize="lg">
                        {campaign.name}
                      </Text>
                      <Badge colorScheme={campaign.is_active ? "green" : "gray"}>
                        {campaign.is_active ? "Active" : "Inactive"}
                      </Badge>
                    </HStack>
                    {user?.is_superuser && hospitals && (
                      <Text fontSize="sm" color="gray.600" mt={1}>
                        Hospital: {hospitals.find((h: HospitalPublic) => h.id === campaign.hospital_id)?.name}
                      </Text>
                    )}
                  </Box>
                  
                  <HStack gap={2}>
                    <Link 
                      to="/campaigns-detail/$campaignId" 
                      params={{ campaignId: campaign.id }}
                    >
                      <IconButton
                        aria-label="View questions"
                        variant="ghost"
                        size="sm"
                      >
                        <FiEye />
                      </IconButton>
                    </Link>
                    <EditCampaign campaign={campaign} />
                    <IconButton
                      aria-label={campaign.is_active ? "Deactivate" : "Activate"}
                      variant="ghost"
                      size="sm"
                      colorScheme={campaign.is_active ? "red" : "green"}
                      onClick={() => toggleCampaignMutation.mutate({
                        campaignId: campaign.id,
                        isActive: !campaign.is_active,
                      })}
                      loading={toggleCampaignMutation.isPending}
                    >
                      {campaign.is_active ? <FiPause /> : <FiPlay />}
                    </IconButton>
                  </HStack>
                </HStack>
              </Box>
            ))}
          </Stack>
        ) : (
          <Box p={8} textAlign="center" color="gray.600">
            <Text>No campaigns found.</Text>
            <Text fontSize="sm" mt={2}>
              Create your first campaign to start collecting feedback.
            </Text>
          </Box>
        )}
      </Stack>
    </Container>
  )
}