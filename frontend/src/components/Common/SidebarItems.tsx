import { Box, Flex, Icon, Text } from "@chakra-ui/react";
import { Link as RouterLink } from "@tanstack/react-router";
import {
  FiHome,
  FiSettings,
  FiUsers,
  FiMessageSquare,
  FiClipboard,
  FiActivity,
  FiMapPin,
  FiFileText,
} from "react-icons/fi";
import type { IconType } from "react-icons/lib";

import useAuth from "@/hooks/useAuth";

const commonItems = [
  { icon: FiHome, title: "Dashboard", path: "/" },
  { icon: FiSettings, title: "User Settings", path: "/settings" },
];

const patientItems = [
  { icon: FiMessageSquare, title: "Give Feedback", path: "/feedback" },
  { icon: FiClipboard, title: "My Feedback", path: "/my-feedback" },
];

interface SidebarItemsProps {
  onClose?: () => void;
}

interface Item {
  icon: IconType;
  title: string;
  path: string;
}

const SidebarItems = ({ onClose }: SidebarItemsProps) => {
  const { user } = useAuth();

  const adminItems: Item[] = [
    { icon: FiUsers, title: "Admin", path: "/admin" },
    { icon: FiMapPin, title: "Hospitals", path: "/hospitals" },
    { icon: FiActivity, title: "Campaigns", path: "/campaigns" },
  ];

  const doctorItems: Item[] = [
    { icon: FiFileText, title: "Patient Visits", path: "/patient-visits" },
  ];

  let finalItems: Item[] = [...commonItems];

  // Add role-specific items based on user type
  if (user?.is_superuser) {
    // Admin users see admin items
    finalItems = [...finalItems, ...adminItems];
  }
  
  // Check user type for role-specific items
  const userType = (user as any)?.user_type?.name;
  
  if (userType === "doctor") {
    // Doctors see doctor-specific items
    finalItems = [...finalItems, ...doctorItems];
  } else if (userType === "patient") {
    // Patients see patient-specific items
    finalItems = [...finalItems, ...patientItems];
  }

  const listItems = finalItems.map(({ icon, title, path }) => (
    <RouterLink key={title} to={path} onClick={onClose}>
      <Flex
        gap={4}
        px={4}
        py={2}
        _hover={{
          background: "gray.subtle",
        }}
        alignItems="center"
        fontSize="sm"
      >
        <Icon as={icon} alignSelf="center" />
        <Text ml={2}>{title}</Text>
      </Flex>
    </RouterLink>
  ));

  return (
    <>
      <Text fontSize="xs" px={4} py={2} fontWeight="bold">
        Menu
      </Text>
      <Box>{listItems}</Box>
    </>
  );
};

export default SidebarItems;
