import React from 'react';
import { Box, Grid, Card, CardContent, Typography, Button, Alert } from '@mui/material';
import { PageHeader } from '@/components/PageHeader';
import { FileText, Languages, Sparkles } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAppSelector } from '@/app/hooks';

export const SpecialistDashboard: React.FC = () => {
  const navigate = useNavigate();
  const { activeOrganization } = useAppSelector((state) => state.auth);

  return (
    <Box>
      <PageHeader
        title="Communication Specialist Studio"
        subtitle={`Multilingual templates, placeholders, and content preparation for ${activeOrganization?.name}.`}
        action={
          <Button
            variant="contained"
            color="primary"
            startIcon={<FileText size={18} />}
            onClick={() => navigate('/app/templates')}
          >
            Templates Library
          </Button>
        }
      />

      <Alert severity="info" sx={{ mb: 3 }}>
        <strong>Persona Boundary:</strong> As a Communication Specialist, you can create and curate reusable
        templates and prepare content for campaigns assigned to you. Campaign approval and distribution are handled
        by Administrators and Campaign Managers.
      </Alert>

      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} sm={4}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  Reusable Templates
                </Typography>
                <FileText size={20} color="#2A1A0E" />
              </Box>
              <Typography variant="h4" fontWeight={700}>
                0
              </Typography>
              <Typography variant="caption" color="text.secondary">
                Curated template library
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={4}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  Language Variants
                </Typography>
                <Languages size={20} color="#2A1A0E" />
              </Box>
              <Typography variant="h4" fontWeight={700}>
                12
              </Typography>
              <Typography variant="caption" color="text.secondary">
                Supported Indian languages
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={4}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  Assigned Campaigns
                </Typography>
                <Sparkles size={20} color="#2A1A0E" />
              </Box>
              <Typography variant="h4" fontWeight={700}>
                0
              </Typography>
              <Typography variant="caption" color="text.secondary">
                Awaiting assignment
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Specialist Content Actions */}
      <Card>
        <CardContent>
          <Typography variant="h6" gutterBottom fontWeight={600}>
            Content Independence Rule
          </Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
            Per the approved architecture: Selecting a reusable template copies content to campaign-specific
            content. Subsequent edits to the template will never overwrite live campaign content.
          </Typography>
          <Button
            variant="outlined"
            startIcon={<FileText size={16} />}
            onClick={() => navigate('/app/templates')}
          >
            Open Template Library
          </Button>
        </CardContent>
      </Card>
    </Box>
  );
};

